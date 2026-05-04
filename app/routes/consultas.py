from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime
import uuid

from app import db
from app.models.consulta import Consulta
from app.models.paciente import Paciente
from app.models.usuario import Usuario
from app.models.clinica import Clinica

from app.services.whatsapp import gerar_link_whatsapp, mensagem_consulta

consultas_bp = Blueprint("consultas", __name__, url_prefix="/consultas")


@consultas_bp.route("/")
@login_required
def listar_consultas():
    if current_user.tipo == "master":
        consultas = Consulta.query.order_by(Consulta.data_hora.desc()).all()
        pacientes_lista = Paciente.query.all()
        medicos_lista = Usuario.query.all()
    else:
        consultas = Consulta.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Consulta.data_hora.desc()).all()

        pacientes_lista = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).all()

        medicos_lista = Usuario.query.filter_by(
            clinica_id=current_user.clinica_id
        ).all()

    pacientes = {p.id: p for p in pacientes_lista}
    medicos = {m.id: m for m in medicos_lista}

    links_whatsapp = {}

    for consulta in consultas:
        # garante token para consultas antigas criadas antes do campo token
        if not consulta.token:
            consulta.token = uuid.uuid4().hex
            db.session.add(consulta)

        paciente = pacientes.get(consulta.paciente_id)

        if paciente and paciente.telefone:
            mensagem = mensagem_consulta(
                paciente.nome,
                consulta.data_hora,
                consulta.tipo,
                consulta.link_video
            )
            links_whatsapp[consulta.id] = gerar_link_whatsapp(paciente.telefone, mensagem)

    db.session.commit()

    return render_template(
        "consultas/index.html",
        consultas=consultas,
        pacientes=pacientes,
        medicos=medicos,
        links_whatsapp=links_whatsapp
    )


@consultas_bp.route("/nova", methods=["GET", "POST"])
@login_required
def nova_consulta():
    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.nome.asc()).all()
        pacientes = Paciente.query.order_by(Paciente.nome.asc()).all()
        medicos = Usuario.query.filter_by(tipo="medico").order_by(Usuario.nome.asc()).all()
    else:
        clinicas = []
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
        data_hora_str = request.form.get("data_hora")
        tipo = request.form.get("tipo", "presencial")
        status = request.form.get("status", "marcada")

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not paciente_id or not data_hora_str or not clinica_id:
            flash("Selecione paciente, data/hora e clínica.", "danger")
            return redirect(url_for("consultas.nova_consulta"))

        paciente = Paciente.query.get(int(paciente_id))

        if not paciente:
            flash("Paciente não encontrado.", "danger")
            return redirect(url_for("consultas.nova_consulta"))

        if current_user.tipo != "master" and paciente.clinica_id != current_user.clinica_id:
            flash("Esse paciente não pertence à sua clínica.", "danger")
            return redirect(url_for("consultas.nova_consulta"))

        link_video = None

        if tipo == "online":
            sala = f"gestclinic-{uuid.uuid4().hex[:10]}"
            link_video = f"https://meet.jit.si/{sala}"

        consulta = Consulta(
            paciente_id=paciente.id,
            medico_id=int(medico_id) if medico_id else None,
            data_hora=datetime.strptime(data_hora_str, "%Y-%m-%dT%H:%M"),
            tipo=tipo,
            status=status,
            link_video=link_video,
            clinica_id=int(clinica_id),
            token=uuid.uuid4().hex
        )

        db.session.add(consulta)
        db.session.commit()

        flash("Consulta agendada com sucesso.", "success")
        return redirect(url_for("consultas.listar_consultas"))

    return render_template(
        "consultas/form.html",
        clinicas=clinicas,
        pacientes=pacientes,
        medicos=medicos
    )