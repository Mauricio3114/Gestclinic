from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Faça login para acessar o sistema."
login_manager.login_message_category = "warning"


def create_app():
    flask_app = Flask(__name__, instance_relative_config=True)
    flask_app.config.from_object("config.Config")

    db.init_app(flask_app)
    login_manager.init_app(flask_app)

    import app.models

    from app.models.usuario import Usuario

    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.pacientes import pacientes_bp
    from app.routes.consultas import consultas_bp
    from app.routes.clinicas import clinicas_bp
    from app.routes.usuarios import usuarios_bp
    from app.routes.prontuarios import prontuarios_bp
    from app.routes.prescricoes import prescricoes_bp
    from app.routes.financeiro import financeiro_bp
    from app.routes.agendamento_publico import agendamento_publico_bp
    from app.routes.paciente_portal import paciente_portal_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(dashboard_bp)
    flask_app.register_blueprint(pacientes_bp)
    flask_app.register_blueprint(consultas_bp)
    flask_app.register_blueprint(clinicas_bp)
    flask_app.register_blueprint(usuarios_bp)
    flask_app.register_blueprint(prontuarios_bp)
    flask_app.register_blueprint(prescricoes_bp)
    flask_app.register_blueprint(financeiro_bp)
    flask_app.register_blueprint(agendamento_publico_bp)
    flask_app.register_blueprint(paciente_portal_bp)

    return flask_app