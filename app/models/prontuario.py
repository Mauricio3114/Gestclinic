from app import db
from datetime import datetime

class Prontuario(db.Model):
    __tablename__ = "prontuarios"

    id = db.Column(db.Integer, primary_key=True)

    paciente_id = db.Column(db.Integer, db.ForeignKey("pacientes.id"), nullable=False)
    medico_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=True)

    queixa_principal = db.Column(db.Text)
    historico_doenca = db.Column(db.Text)
    diagnostico = db.Column(db.Text)
    conduta = db.Column(db.Text)
    observacoes = db.Column(db.Text)

    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    clinica_id = db.Column(db.Integer, db.ForeignKey("clinicas.id"), nullable=False)