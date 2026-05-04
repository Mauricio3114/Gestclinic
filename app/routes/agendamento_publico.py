from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime
import uuid

from app import db
from app.models.clinica import Clinica
from app.models.consulta import Consulta
from app.models.paciente import Paciente
from app.models.usuario import Usuario

agendamento_publico_bp = Blueprint("agendamento_publico", __name__)


@agendamento_publico_bp.route("/agendamento/<slug>", methods=["GET", "POST"])
def agendar(slug):
    clinica = Clinica.query.filter_by(slug=slug).first_or_404()

    medicos = Usuario.query.filter_by(
        clinica_id=clinica.id,
        tipo="medico"
    ).all()

    if request.method == "POST":
        nome = request.form.get("nome")
        telefone = request.form.get("telefone")
        medico_id = request.form.get("medico_id")
        data_hora = request.form.get("data_hora")
        tipo = request.form.get("tipo")

        paciente = Paciente.query.filter_by(
            telefone=telefone,
            clinica_id=clinica.id
        ).first()

        if not paciente:
            paciente = Paciente(
                nome=nome,
                telefone=telefone,
                clinica_id=clinica.id
            )
            db.session.add(paciente)
            db.session.flush()

        link_video = None

        if tipo == "online":
            sala = f"gestclinic-{uuid.uuid4().hex[:10]}"
            link_video = f"https://meet.jit.si/{sala}"

        consulta = Consulta(
            paciente_id=paciente.id,
            medico_id=int(medico_id),
            data_hora=datetime.strptime(data_hora, "%Y-%m-%dT%H:%M"),
            tipo=tipo,
            status="marcada",
            link_video=link_video,
            clinica_id=clinica.id
        )

        db.session.add(consulta)
        db.session.commit()

        flash("Consulta agendada com sucesso!", "success")
        return redirect(url_for("agendamento_publico.agendar", slug=slug))

    return render_template(
        "agendamento_publico.html",
        clinica=clinica,
        medicos=medicos
    )