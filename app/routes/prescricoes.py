from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)

from app import db
from app.models.prescricao import Prescricao
from app.models.paciente import Paciente
from app.models.usuario import Usuario
from app.models.clinica import Clinica

prescricoes_bp = Blueprint("prescricoes", __name__, url_prefix="/prescricoes")


@prescricoes_bp.route("/")
@login_required
def listar_prescricoes():
    if current_user.tipo == "master":
        prescricoes = Prescricao.query.order_by(Prescricao.id.desc()).all()
        pacientes = {p.id: p for p in Paciente.query.all()}
        medicos = {m.id: m for m in Usuario.query.all()}
    else:
        prescricoes = Prescricao.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Prescricao.id.desc()).all()

        pacientes = {
            p.id: p for p in Paciente.query.filter_by(
                clinica_id=current_user.clinica_id
            ).all()
        }

        medicos = {
            m.id: m for m in Usuario.query.filter_by(
                clinica_id=current_user.clinica_id
            ).all()
        }

    return render_template(
        "prescricoes/index.html",
        prescricoes=prescricoes,
        pacientes=pacientes,
        medicos=medicos
    )


@prescricoes_bp.route("/nova", methods=["GET", "POST"])
@login_required
def nova_prescricao():
    if current_user.tipo == "master":
        pacientes = Paciente.query.order_by(Paciente.nome.asc()).all()
        medicos = Usuario.query.filter_by(tipo="medico").order_by(Usuario.nome.asc()).all()
    else:
        pacientes = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Paciente.nome.asc()).all()

        medicos = Usuario.query.filter_by(
            clinica_id=current_user.clinica_id,
            tipo="medico"
        ).order_by(Usuario.nome.asc()).all()

    if request.method == "POST":
        paciente_id = request.form.get("paciente_id")
        medico_id = request.form.get("medico_id")
        medicamentos = request.form.get("medicamentos")
        orientacoes = request.form.get("orientacoes")

        if not paciente_id or not medicamentos:
            flash("Informe o paciente e os medicamentos.", "danger")
            return redirect(url_for("prescricoes.nova_prescricao"))

        paciente = Paciente.query.get(int(paciente_id))

        if current_user.tipo == "master":
            clinica_id = paciente.clinica_id
        else:
            clinica_id = current_user.clinica_id

        prescricao = Prescricao(
            paciente_id=int(paciente_id),
            medico_id=int(medico_id) if medico_id else None,
            medicamentos=medicamentos,
            orientacoes=orientacoes,
            clinica_id=clinica_id
        )

        db.session.add(prescricao)
        db.session.commit()

        flash("Receita criada com sucesso.", "success")
        return redirect(url_for("prescricoes.listar_prescricoes"))

    return render_template("prescricoes/form.html", pacientes=pacientes, medicos=medicos)


@prescricoes_bp.route("/pdf/<int:prescricao_id>")
@login_required
def gerar_pdf(prescricao_id):
    prescricao = Prescricao.query.get_or_404(prescricao_id)

    if current_user.tipo != "master" and prescricao.clinica_id != current_user.clinica_id:
        flash("Acesso negado.", "danger")
        return redirect(url_for("prescricoes.listar_prescricoes"))

    paciente = Paciente.query.get(prescricao.paciente_id)
    medico = Usuario.query.get(prescricao.medico_id) if prescricao.medico_id else None
    clinica = Clinica.query.get(prescricao.clinica_id)

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    styles = getSampleStyleSheet()

    titulo = ParagraphStyle(
        "Titulo",
        parent=styles["Title"],
        fontSize=22,
        textColor=colors.HexColor("#0f766e"),
        spaceAfter=12
    )

    subtitulo = ParagraphStyle(
        "Subtitulo",
        parent=styles["Normal"],
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        leading=14
    )

    secao = ParagraphStyle(
        "Secao",
        parent=styles["Heading3"],
        fontSize=13,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=12,
        spaceAfter=8
    )

    texto = ParagraphStyle(
        "Texto",
        parent=styles["Normal"],
        fontSize=11,
        leading=16
    )

    elements = []

    nome_clinica = clinica.nome if clinica else "GestClinic"
    telefone_clinica = clinica.telefone if clinica and clinica.telefone else "-"
    endereco_clinica = clinica.endereco if clinica and clinica.endereco else "-"
    cidade_estado = ""
    if clinica:
        cidade_estado = f"{clinica.cidade or ''} {clinica.estado or ''}".strip()

    cabecalho = [
        [
            Paragraph(f"<b>{nome_clinica}</b>", titulo),
            Paragraph("<b>RECEITA MÉDICA</b>", titulo)
        ],
        [
            Paragraph(
                f"Telefone: {telefone_clinica}<br/>Endereço: {endereco_clinica}<br/>{cidade_estado}",
                subtitulo
            ),
            Paragraph(
                f"Emitida em: {datetime.now().strftime('%d/%m/%Y às %H:%M')}",
                subtitulo
            )
        ]
    ]

    tabela_cabecalho = Table(cabecalho, colWidths=[10 * cm, 7 * cm])
    tabela_cabecalho.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#ecfdf5")),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#0f766e")),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#99f6e4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("PADDING", (0, 0), (-1, -1), 12),
    ]))

    elements.append(tabela_cabecalho)
    elements.append(Spacer(1, 18))

    dados = [
        ["Paciente", paciente.nome if paciente else "-"],
        ["Telefone", paciente.telefone if paciente and paciente.telefone else "-"],
        ["CPF", paciente.cpf if paciente and paciente.cpf else "-"],
        ["Médico", medico.nome if medico else "-"],
    ]

    tabela_dados = Table(dados, colWidths=[4 * cm, 13 * cm])
    tabela_dados.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f1f5f9")),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0f172a")),
        ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#cbd5e1")),
        ("INNERGRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
    ]))

    elements.append(tabela_dados)
    elements.append(Spacer(1, 18))

    elements.append(Paragraph("Medicamentos", secao))
    elements.append(Paragraph((prescricao.medicamentos or "-").replace("\n", "<br/>"), texto))

    elements.append(Spacer(1, 14))

    elements.append(Paragraph("Orientações", secao))
    elements.append(Paragraph((prescricao.orientacoes or "-").replace("\n", "<br/>"), texto))

    elements.append(Spacer(1, 60))

    assinatura = [
        ["________________________________________"],
        [medico.nome if medico else "Assinatura do médico"],
        ["CRM: ____________________"]
    ]

    tabela_assinatura = Table(assinatura, colWidths=[17 * cm])
    tabela_assinatura.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("TEXTCOLOR", (0, 1), (0, 1), colors.HexColor("#0f172a")),
        ("FONTNAME", (0, 1), (0, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
    ]))

    elements.append(tabela_assinatura)

    doc.build(elements)

    buffer.seek(0)

    nome_arquivo = f"receita_{paciente.nome if paciente else 'paciente'}.pdf".replace(" ", "_")

    return send_file(
        buffer,
        as_attachment=True,
        download_name=nome_arquivo,
        mimetype="application/pdf"
    )