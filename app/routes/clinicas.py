from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash
import random
import string

from app import db
from app.models.clinica import Clinica
from app.models.usuario import Usuario

clinicas_bp = Blueprint("clinicas", __name__, url_prefix="/clinicas")


def gerar_senha(tamanho=8):
    letras = string.ascii_letters
    numeros = string.digits
    especiais = "@#"
    base = letras + numeros + especiais
    return "".join(random.choice(base) for _ in range(tamanho))


@clinicas_bp.route("/")
@login_required
def listar_clinicas():
    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.id.desc()).all()
    else:
        clinicas = Clinica.query.filter_by(id=current_user.clinica_id).all()

    return render_template("clinicas/index.html", clinicas=clinicas)


@clinicas_bp.route("/nova", methods=["GET", "POST"])
@login_required
def nova_clinica():
    if current_user.tipo != "master":
        flash("Apenas o usuário master pode cadastrar clínicas.", "danger")
        return redirect(url_for("clinicas.listar_clinicas"))

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        nome_responsavel = request.form.get("nome_responsavel", "").strip()
        email = request.form.get("email", "").strip().lower()
        telefone = request.form.get("telefone", "").strip()
        endereco = request.form.get("endereco", "").strip()
        cidade = request.form.get("cidade", "").strip()
        estado = request.form.get("estado", "").strip().upper()
        plano = request.form.get("plano", "basico")
        cor_principal = request.form.get("cor_principal", "#0f766e")

        if not nome:
            flash("Informe o nome da clínica.", "danger")
            return redirect(url_for("clinicas.nova_clinica"))

        if not email:
            flash("Informe o e-mail da clínica. Ele será usado para criar o login automático.", "danger")
            return redirect(url_for("clinicas.nova_clinica"))

        usuario_existente = Usuario.query.filter_by(email=email).first()
        if usuario_existente:
            flash("Já existe um usuário com esse e-mail. Use outro e-mail para criar a clínica.", "danger")
            return redirect(url_for("clinicas.nova_clinica"))

        clinica = Clinica(
            nome=nome,
            nome_responsavel=nome_responsavel,
            email=email,
            telefone=telefone,
            endereco=endereco,
            cidade=cidade,
            estado=estado,
            plano=plano,
            cor_principal=cor_principal,
            status="ativa"
        )

        db.session.add(clinica)
        db.session.flush()

        senha_gerada = gerar_senha()

        usuario_admin = Usuario(
            nome=nome_responsavel or f"Admin {nome}",
            email=email,
            senha=generate_password_hash(senha_gerada),
            tipo="admin",
            ativo=True,
            clinica_id=clinica.id
        )

        db.session.add(usuario_admin)
        db.session.commit()

        flash(
            f"Clínica cadastrada com sucesso. Login criado: {email} | Senha: {senha_gerada}",
            "success"
        )

        return redirect(url_for("clinicas.listar_clinicas"))

    return render_template("clinicas/form.html")