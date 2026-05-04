from app import db
from datetime import datetime, date

class Financeiro(db.Model):
    __tablename__ = "financeiro"

    id = db.Column(db.Integer, primary_key=True)

    descricao = db.Column(db.String(255), nullable=False)
    tipo = db.Column(db.String(20), default="receita")  # receita / despesa
    valor = db.Column(db.Float, nullable=False, default=0.0)
    status = db.Column(db.String(20), default="pendente")  # pago / pendente
    forma_pagamento = db.Column(db.String(50))

    data_lancamento = db.Column(db.Date, default=date.today)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    paciente_id = db.Column(db.Integer, db.ForeignKey("pacientes.id"), nullable=True)
    clinica_id = db.Column(db.Integer, db.ForeignKey("clinicas.id"), nullable=False)