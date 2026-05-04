from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, date

from app import db
from app.models.financeiro import Financeiro
from app.models.paciente import Paciente
from app.models.clinica import Clinica

financeiro_bp = Blueprint("financeiro", __name__, url_prefix="/financeiro")


@financeiro_bp.route("/")
@login_required
def listar_financeiro():
    if current_user.tipo == "master":
        lancamentos = Financeiro.query.order_by(Financeiro.data_lancamento.desc()).all()
        pacientes = {p.id: p for p in Paciente.query.all()}
    else:
        lancamentos = Financeiro.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Financeiro.data_lancamento.desc()).all()

        pacientes = {
            p.id: p for p in Paciente.query.filter_by(
                clinica_id=current_user.clinica_id
            ).all()
        }

    total_receitas = sum(l.valor for l in lancamentos if l.tipo == "receita")
    total_despesas = sum(l.valor for l in lancamentos if l.tipo == "despesa")
    saldo = total_receitas - total_despesas

    pendentes = sum(l.valor for l in lancamentos if l.status == "pendente")

    return render_template(
        "financeiro/index.html",
        lancamentos=lancamentos,
        pacientes=pacientes,
        total_receitas=total_receitas,
        total_despesas=total_despesas,
        saldo=saldo,
        pendentes=pendentes
    )


@financeiro_bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo_lancamento():
    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.nome.asc()).all()
        pacientes = Paciente.query.order_by(Paciente.nome.asc()).all()
    else:
        clinicas = []
        pacientes = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Paciente.nome.asc()).all()

    if request.method == "POST":
        descricao = request.form.get("descricao", "").strip()
        tipo = request.form.get("tipo", "receita")
        valor = request.form.get("valor", "0").replace(",", ".")
        status = request.form.get("status", "pendente")
        forma_pagamento = request.form.get("forma_pagamento", "")
        paciente_id = request.form.get("paciente_id")
        data_lancamento = request.form.get("data_lancamento")

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not descricao or not valor or not clinica_id:
            flash("Preencha descrição, valor e clínica.", "danger")
            return redirect(url_for("financeiro.novo_lancamento"))

        lancamento = Financeiro(
            descricao=descricao,
            tipo=tipo,
            valor=float(valor),
            status=status,
            forma_pagamento=forma_pagamento,
            paciente_id=int(paciente_id) if paciente_id else None,
            clinica_id=int(clinica_id),
            data_lancamento=datetime.strptime(data_lancamento, "%Y-%m-%d").date() if data_lancamento else date.today()
        )

        db.session.add(lancamento)
        db.session.commit()

        flash("Lançamento financeiro salvo com sucesso.", "success")
        return redirect(url_for("financeiro.listar_financeiro"))

    return render_template(
        "financeiro/form.html",
        clinicas=clinicas,
        pacientes=pacientes
    )