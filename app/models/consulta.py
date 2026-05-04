from app import db
import uuid


class Consulta(db.Model):
    __tablename__ = "consultas"

    id = db.Column(db.Integer, primary_key=True)

    paciente_id = db.Column(db.Integer, db.ForeignKey("pacientes.id"))
    medico_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))

    data_hora = db.Column(db.DateTime)
    tipo = db.Column(db.String(20))  # presencial / online
    status = db.Column(db.String(20), default="marcada")

    link_video = db.Column(db.String(255))

    clinica_id = db.Column(db.Integer, db.ForeignKey("clinicas.id"))

    token = db.Column(db.String(100), unique=True, default=lambda: uuid.uuid4().hex)