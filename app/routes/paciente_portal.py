from flask import Blueprint, render_template
from app.models.consulta import Consulta
from app.models.paciente import Paciente
from app.models.usuario import Usuario

paciente_portal_bp = Blueprint("paciente_portal", __name__)


@paciente_portal_bp.route("/paciente/consulta/<token>")
def ver_consulta(token):
    consulta = Consulta.query.filter_by(token=token).first_or_404()

    paciente = Paciente.query.get(consulta.paciente_id)
    medico = Usuario.query.get(consulta.medico_id) if consulta.medico_id else None

    return render_template(
        "paciente_portal.html",
        consulta=consulta,
        paciente=paciente,
        medico=medico
    )