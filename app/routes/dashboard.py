from flask import Blueprint, render_template
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta

from app.models.consulta import Consulta
from app.models.paciente import Paciente
from app.models.clinica import Clinica
from app.models.usuario import Usuario
from app.models.financeiro import Financeiro
from app.models.prontuario import Prontuario
from app.models.prescricao import Prescricao

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def dashboard():
    hoje = date.today()
    amanha = hoje + timedelta(days=1)

    inicio_hoje = datetime.combine(hoje, datetime.min.time())
    fim_hoje = datetime.combine(hoje, datetime.max.time())

    inicio_amanha = datetime.combine(amanha, datetime.min.time())
    fim_amanha = datetime.combine(amanha, datetime.max.time())

    inicio_mes = datetime(hoje.year, hoje.month, 1)

    if current_user.tipo == "master":
        total_pacientes = Paciente.query.count()
        total_consultas = Consulta.query.count()
        total_clinicas = Clinica.query.count()
        total_medicos = Usuario.query.filter_by(tipo="medico").count()

        consultas_base = Consulta.query
        pacientes_base = Paciente.query
        usuarios_base = Usuario.query
        financeiro_base = Financeiro.query
        prontuarios_base = Prontuario.query
        prescricoes_base = Prescricao.query

    else:
        total_pacientes = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).count()

        total_consultas = Consulta.query.filter_by(
            clinica_id=current_user.clinica_id
        ).count()

        total_clinicas = 1

        total_medicos = Usuario.query.filter_by(
            clinica_id=current_user.clinica_id,
            tipo="medico"
        ).count()

        consultas_base = Consulta.query.filter_by(clinica_id=current_user.clinica_id)
        pacientes_base = Paciente.query.filter_by(clinica_id=current_user.clinica_id)
        usuarios_base = Usuario.query.filter_by(clinica_id=current_user.clinica_id)
        financeiro_base = Financeiro.query.filter_by(clinica_id=current_user.clinica_id)
        prontuarios_base = Prontuario.query.filter_by(clinica_id=current_user.clinica_id)
        prescricoes_base = Prescricao.query.filter_by(clinica_id=current_user.clinica_id)

    consultas_hoje = consultas_base.filter(
        Consulta.data_hora >= inicio_hoje,
        Consulta.data_hora <= fim_hoje
    ).count()

    consultas_amanha = consultas_base.filter(
        Consulta.data_hora >= inicio_amanha,
        Consulta.data_hora <= fim_amanha
    ).count()

    consultas_online = consultas_base.filter_by(tipo="online").count()
    consultas_presenciais = consultas_base.filter_by(tipo="presencial").count()

    consultas_confirmadas = consultas_base.filter_by(status="confirmada").count()
    consultas_marcadas = consultas_base.filter_by(status="marcada").count()
    consultas_canceladas = consultas_base.filter_by(status="cancelada").count()
    consultas_realizadas = consultas_base.filter_by(status="realizada").count()

    total_usuarios = usuarios_base.count()
    total_secretarias = usuarios_base.filter_by(tipo="secretaria").count()

    total_prontuarios = prontuarios_base.count()
    total_receitas_emitidas = prescricoes_base.count()

    pacientes_mes = pacientes_base.filter(
        Paciente.criado_em >= inicio_mes
    ).count()

    prontuarios_mes = prontuarios_base.filter(
        Prontuario.criado_em >= inicio_mes
    ).count()

    receitas = financeiro_base.filter_by(tipo="receita").all()
    despesas = financeiro_base.filter_by(tipo="despesa").all()

    total_receitas = sum(item.valor for item in receitas)
    total_despesas = sum(item.valor for item in despesas)
    saldo = total_receitas - total_despesas

    proximas_consultas = consultas_base.filter(
        Consulta.data_hora >= datetime.now()
    ).order_by(Consulta.data_hora.asc()).limit(6).all()

    ultimos_pacientes = pacientes_base.order_by(Paciente.id.desc()).limit(5).all()

    pacientes = {p.id: p for p in pacientes_base.all()}
    medicos = {m.id: m for m in usuarios_base.all()}

    ultimos_7_dias_labels = []
    ultimos_7_dias_valores = []

    for i in range(6, -1, -1):
        dia = hoje - timedelta(days=i)
        inicio = datetime.combine(dia, datetime.min.time())
        fim = datetime.combine(dia, datetime.max.time())

        quantidade = consultas_base.filter(
            Consulta.data_hora >= inicio,
            Consulta.data_hora <= fim
        ).count()

        ultimos_7_dias_labels.append(dia.strftime("%d/%m"))
        ultimos_7_dias_valores.append(quantidade)

    return render_template(
        "dashboard/index.html",
        total_pacientes=total_pacientes,
        total_consultas=total_consultas,
        consultas_hoje=consultas_hoje,
        consultas_amanha=consultas_amanha,
        total_clinicas=total_clinicas,
        total_medicos=total_medicos,
        total_usuarios=total_usuarios,
        total_secretarias=total_secretarias,
        consultas_online=consultas_online,
        consultas_presenciais=consultas_presenciais,
        consultas_confirmadas=consultas_confirmadas,
        consultas_marcadas=consultas_marcadas,
        consultas_canceladas=consultas_canceladas,
        consultas_realizadas=consultas_realizadas,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        saldo=saldo,
        total_prontuarios=total_prontuarios,
        total_receitas_emitidas=total_receitas_emitidas,
        pacientes_mes=pacientes_mes,
        prontuarios_mes=prontuarios_mes,
        proximas_consultas=proximas_consultas,
        ultimos_pacientes=ultimos_pacientes,
        pacientes=pacientes,
        medicos=medicos,
        ultimos_7_dias_labels=ultimos_7_dias_labels,
        ultimos_7_dias_valores=ultimos_7_dias_valores
    )