from app import create_app, db
from app.models import Usuario, Clinica, Paciente, Consulta, Prontuario, Financeiro, Prescricao
from werkzeug.security import generate_password_hash

app = create_app()


def criar_usuario_master():
    email = "admin@gestclinic.com"
    senha = "123456"

    usuario = Usuario.query.filter_by(email=email).first()

    if not usuario:
        novo_usuario = Usuario(
            nome="Administrador Master",
            email=email,
            senha=generate_password_hash(senha),
            tipo="master",
            ativo=True,
            clinica_id=None
        )

        db.session.add(novo_usuario)
        db.session.commit()

        print("Usuário master criado:")
        print("E-mail: admin@gestclinic.com")
        print("Senha: 123456")


with app.app_context():
    db.create_all()
    criar_usuario_master()


if __name__ == "__main__":
    app.run(debug=True)