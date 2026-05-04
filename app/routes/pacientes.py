import csv
from io import TextIOWrapper
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from openpyxl import load_workbook

from app import db
from app.models.paciente import Paciente
from app.models.clinica import Clinica

pacientes_bp = Blueprint("pacientes", __name__, url_prefix="/pacientes")


def normalizar_coluna(nome):
    if not nome:
        return ""
    return str(nome).strip().lower().replace(" ", "_").replace("-", "_")


def pegar_valor(linha, nomes_possiveis):
    for nome in nomes_possiveis:
        if nome in linha and linha[nome]:
            return str(linha[nome]).strip()
    return ""


def limpar_telefone(telefone):
    return "".join(filter(str.isdigit, telefone or ""))


def converter_data(valor):
    if not valor:
        return None

    if hasattr(valor, "date"):
        return valor.date()

    valor = str(valor).strip()

    formatos = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"]

    for formato in formatos:
        try:
            return datetime.strptime(valor, formato).date()
        except ValueError:
            pass

    return None


@pacientes_bp.route("/")
@login_required
def listar_pacientes():
    if current_user.tipo == "master":
        pacientes = Paciente.query.order_by(Paciente.id.desc()).all()
    else:
        pacientes = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Paciente.id.desc()).all()

    total_pacientes = len(pacientes)
    com_telefone = len([p for p in pacientes if p.telefone])
    com_email = len([p for p in pacientes if p.email])

    return render_template(
        "pacientes/index.html",
        pacientes=pacientes,
        total_pacientes=total_pacientes,
        com_telefone=com_telefone,
        com_email=com_email
    )


@pacientes_bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo_paciente():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        cpf = request.form.get("cpf", "").strip()
        email = request.form.get("email", "").strip().lower()
        data_nascimento = request.form.get("data_nascimento")
        endereco = request.form.get("endereco", "").strip()
        convenio = request.form.get("convenio", "Particular")
        observacoes = request.form.get("observacoes", "").strip()

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not nome:
            flash("Informe o nome do paciente.", "danger")
            return redirect(url_for("pacientes.novo_paciente"))

        if not clinica_id:
            flash("Clínica não identificada.", "danger")
            return redirect(url_for("pacientes.novo_paciente"))

        telefone_limpo = limpar_telefone(telefone)

        existente = None

        if telefone_limpo:
            existente = Paciente.query.filter_by(
                telefone=telefone_limpo,
                clinica_id=int(clinica_id)
            ).first()

        if not existente and cpf:
            existente = Paciente.query.filter_by(
                cpf=cpf,
                clinica_id=int(clinica_id)
            ).first()

        if existente:
            flash("Paciente já cadastrado com esse telefone ou CPF.", "warning")
            return redirect(url_for("pacientes.listar_pacientes"))

        paciente = Paciente(
            nome=nome,
            telefone=telefone_limpo,
            cpf=cpf,
            email=email,
            data_nascimento=converter_data(data_nascimento),
            endereco=endereco,
            convenio=convenio or "Particular",
            observacoes=observacoes,
            clinica_id=int(clinica_id)
        )

        db.session.add(paciente)
        db.session.commit()

        flash("Paciente cadastrado com sucesso.", "success")
        return redirect(url_for("pacientes.listar_pacientes"))

    clinicas = Clinica.query.order_by(Clinica.nome.asc()).all() if current_user.tipo == "master" else []
    return render_template("pacientes/form.html", clinicas=clinicas, paciente=None)


@pacientes_bp.route("/editar/<int:paciente_id>", methods=["GET", "POST"])
@login_required
def editar_paciente(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)

    if current_user.tipo != "master" and paciente.clinica_id != current_user.clinica_id:
        flash("Sem permissão para editar este paciente.", "danger")
        return redirect(url_for("pacientes.listar_pacientes"))

    if request.method == "POST":
        paciente.nome = request.form.get("nome", "").strip()
        paciente.telefone = limpar_telefone(request.form.get("telefone", "").strip())
        paciente.cpf = request.form.get("cpf", "").strip()
        paciente.email = request.form.get("email", "").strip().lower()
        paciente.data_nascimento = converter_data(request.form.get("data_nascimento"))
        paciente.endereco = request.form.get("endereco", "").strip()
        paciente.convenio = request.form.get("convenio", "Particular")
        paciente.observacoes = request.form.get("observacoes", "").strip()

        if not paciente.nome:
            flash("Informe o nome do paciente.", "danger")
            return redirect(url_for("pacientes.editar_paciente", paciente_id=paciente.id))

        db.session.commit()

        flash("Paciente atualizado com sucesso.", "success")
        return redirect(url_for("pacientes.listar_pacientes"))

    clinicas = Clinica.query.order_by(Clinica.nome.asc()).all() if current_user.tipo == "master" else []
    return render_template("pacientes/form.html", clinicas=clinicas, paciente=paciente)


@pacientes_bp.route("/excluir/<int:paciente_id>")
@login_required
def excluir_paciente(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)

    if current_user.tipo != "master" and paciente.clinica_id != current_user.clinica_id:
        flash("Sem permissão para excluir este paciente.", "danger")
        return redirect(url_for("pacientes.listar_pacientes"))

    db.session.delete(paciente)
    db.session.commit()

    flash("Paciente excluído com sucesso.", "success")
    return redirect(url_for("pacientes.listar_pacientes"))


@pacientes_bp.route("/importar", methods=["GET", "POST"])
@login_required
def importar_pacientes():
    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.nome.asc()).all()
    else:
        clinicas = []

    if request.method == "POST":
        arquivo = request.files.get("arquivo")

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not clinica_id:
            flash("Selecione a clínica para importar os pacientes.", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        if not arquivo or arquivo.filename == "":
            flash("Selecione um arquivo Excel ou CSV.", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        nome_arquivo = arquivo.filename.lower()
        linhas = []

        try:
            if nome_arquivo.endswith(".csv"):
                stream = TextIOWrapper(arquivo.stream, encoding="utf-8-sig")
                leitor = csv.DictReader(stream)

                for row in leitor:
                    linhas.append({normalizar_coluna(k): v for k, v in row.items()})

            elif nome_arquivo.endswith(".xlsx"):
                workbook = load_workbook(arquivo, data_only=True)
                sheet = workbook.active

                cabecalhos = []
                for cell in sheet[1]:
                    cabecalhos.append(normalizar_coluna(cell.value))

                for row in sheet.iter_rows(min_row=2, values_only=True):
                    linha = {}
                    for index, valor in enumerate(row):
                        if index < len(cabecalhos):
                            linha[cabecalhos[index]] = valor
                    linhas.append(linha)

            else:
                flash("Formato inválido. Use .xlsx ou .csv.", "danger")
                return redirect(url_for("pacientes.importar_pacientes"))

        except Exception as erro:
            flash(f"Erro ao ler arquivo: {erro}", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        importados = 0
        ignorados = 0

        for linha in linhas:
            nome = pegar_valor(linha, ["nome", "paciente", "nome_completo", "cliente"])
            telefone = pegar_valor(linha, ["telefone", "celular", "whatsapp", "fone"])
            cpf = pegar_valor(linha, ["cpf", "documento"])
            email = pegar_valor(linha, ["email", "e_mail"])
            endereco = pegar_valor(linha, ["endereco", "endereço", "rua", "endereco_completo"])
            cidade = pegar_valor(linha, ["cidade"])
            estado = pegar_valor(linha, ["estado", "uf"])
            convenio = pegar_valor(linha, ["convenio", "convênio"]) or "Particular"
            observacoes = pegar_valor(linha, ["observacoes", "observações", "obs"])
            data_nascimento = pegar_valor(linha, ["data_nascimento", "nascimento"])

            telefone = limpar_telefone(telefone)

            if not nome:
                ignorados += 1
                continue

            existente = None

            if telefone:
                existente = Paciente.query.filter_by(
                    telefone=telefone,
                    clinica_id=int(clinica_id)
                ).first()

            if not existente and cpf:
                existente = Paciente.query.filter_by(
                    cpf=cpf,
                    clinica_id=int(clinica_id)
                ).first()

            if existente:
                ignorados += 1
                continue

            paciente = Paciente(
                nome=nome,
                telefone=telefone,
                cpf=cpf,
                email=email,
                endereco=endereco,
                cidade=cidade,
                estado=estado[:2].upper() if estado else None,
                convenio=convenio,
                observacoes=observacoes,
                data_nascimento=converter_data(data_nascimento),
                clinica_id=int(clinica_id)
            )

            db.session.add(paciente)
            importados += 1

        db.session.commit()

        flash(f"Importação concluída: {importados} pacientes importados e {ignorados} ignorados.", "success")
        return redirect(url_for("pacientes.listar_pacientes"))

    return render_template("pacientes/importar.html", clinicas=clinicas)