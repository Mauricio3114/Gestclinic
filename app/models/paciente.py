from app import db
from datetime import datetime


class Paciente(db.Model):
    __tablename__ = "pacientes"

    id = db.Column(db.Integer, primary_key=True)

    nome = db.Column(db.String(150), nullable=False)
    cpf = db.Column(db.String(20))
    telefone = db.Column(db.String(20))
    email = db.Column(db.String(150))

    data_nascimento = db.Column(db.Date)

    endereco = db.Column(db.String(255))
    cidade = db.Column(db.String(100))
    estado = db.Column(db.String(2))
    convenio = db.Column(db.String(80), default="Particular")

    observacoes = db.Column(db.Text)

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    clinica_id = db.Column(db.Integer, db.ForeignKey("clinicas.id"), nullable=False)