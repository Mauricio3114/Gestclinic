from app import db
from datetime import datetime

class Prescricao(db.Model):
    __tablename__ = "prescricoes"

    id = db.Column(db.Integer, primary_key=True)

    paciente_id = db.Column(db.Integer, db.ForeignKey("pacientes.id"), nullable=False)
    medico_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))

    medicamentos = db.Column(db.Text, nullable=False)
    orientacoes = db.Column(db.Text)

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    clinica_id = db.Column(db.Integer, db.ForeignKey("clinicas.id"), nullable=False)