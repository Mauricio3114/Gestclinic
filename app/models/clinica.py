from app import db
from datetime import datetime


class Clinica(db.Model):
    __tablename__ = "clinicas"

    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(150), nullable=False)
    slug = db.Column(db.String(120), unique=True, nullable=True)

    nome_responsavel = db.Column(db.String(150))
    email = db.Column(db.String(150))
    telefone = db.Column(db.String(20))

    endereco = db.Column(db.String(255))
    cidade = db.Column(db.String(100))
    estado = db.Column(db.String(2))

    plano = db.Column(db.String(50), default="basico")
    status = db.Column(db.String(30), default="ativa")

    cor_principal = db.Column(db.String(20), default="#0f766e")
    logo = db.Column(db.String(255))

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)