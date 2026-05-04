from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from app import db
from app.models.prontuario import Prontuario
from app.models.paciente import Paciente
from app.models.usuario import Usuario

prontuarios_bp = Blueprint("prontuarios", __name__, url_prefix="/prontuarios")


@prontuarios_bp.route("/")
@login_required
def listar_prontuarios():
    if current_user.tipo == "master":
        prontuarios = Prontuario.query.order_by(Prontuario.id.desc()).all()
        pacientes = {p.id: p for p in Paciente.query.all()}
        medicos = {m.id: m for m in Usuario.query.all()}
    else:
        prontuarios = Prontuario.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Prontuario.id.desc()).all()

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
        "prontuarios/index.html",
        prontuarios=prontuarios,
        pacientes=pacientes,
        medicos=medicos
    )


@prontuarios_bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo_prontuario():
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

        if not paciente_id:
            flash("Selecione o paciente.", "danger")
            return redirect(url_for("prontuarios.novo_prontuario"))

        paciente = Paciente.query.get(int(paciente_id))

        if not paciente:
            flash("Paciente não encontrado.", "danger")
            return redirect(url_for("prontuarios.novo_prontuario"))

        if current_user.tipo == "master":
            clinica_id = paciente.clinica_id
        else:
            clinica_id = current_user.clinica_id

        prontuario = Prontuario(
            paciente_id=int(paciente_id),
            medico_id=int(medico_id) if medico_id else None,
            queixa_principal=request.form.get("queixa_principal"),
            historico_doenca=request.form.get("historico_doenca"),
            diagnostico=request.form.get("diagnostico"),
            conduta=request.form.get("conduta"),
            observacoes=request.form.get("observacoes"),
            clinica_id=clinica_id
        )

        db.session.add(prontuario)
        db.session.commit()

        flash("Prontuário salvo com sucesso.", "success")
        return redirect(url_for("prontuarios.listar_prontuarios"))

    return render_template(
        "prontuarios/form.html",
        pacientes=pacientes,
        medicos=medicos
    )


@prontuarios_bp.route("/<int:prontuario_id>")
@login_required
def visualizar_prontuario(prontuario_id):
    prontuario = Prontuario.query.get_or_404(prontuario_id)

    if current_user.tipo != "master" and prontuario.clinica_id != current_user.clinica_id:
        flash("Acesso negado.", "danger")
        return redirect(url_for("prontuarios.listar_prontuarios"))

    paciente = Paciente.query.get(prontuario.paciente_id)
    medico = Usuario.query.get(prontuario.medico_id) if prontuario.medico_id else None

    return render_template(
        "prontuarios/visualizar.html",
        prontuario=prontuario,
        paciente=paciente,
        medico=medico
    )