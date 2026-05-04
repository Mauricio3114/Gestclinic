from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from werkzeug.security import generate_password_hash

from app import db
from app.models.usuario import Usuario
from app.models.clinica import Clinica

usuarios_bp = Blueprint("usuarios", __name__, url_prefix="/usuarios")


@usuarios_bp.route("/")
@login_required
def listar_usuarios():
    if current_user.tipo == "master":
        usuarios = Usuario.query.order_by(Usuario.id.desc()).all()
    else:
        usuarios = Usuario.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Usuario.id.desc()).all()

    return render_template("usuarios/index.html", usuarios=usuarios)


@usuarios_bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo_usuario():
    if current_user.tipo not in ["master", "admin"]:
        flash("Sem permissão.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.nome.asc()).all()
    else:
        clinicas = Clinica.query.filter_by(id=current_user.clinica_id).all()

    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        tipo = request.form.get("tipo", "medico")

        if tipo in ["medico", "secretaria"]:
            senha = "123456"
        else:
            senha = request.form.get("senha", "").strip()

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not nome or not email:
            flash("Preencha nome e e-mail.", "danger")
            return redirect(url_for("usuarios.novo_usuario"))

        if tipo == "admin" and not senha:
            flash("Informe a senha do admin.", "danger")
            return redirect(url_for("usuarios.novo_usuario"))

        if not clinica_id:
            flash("Selecione a clínica.", "danger")
            return redirect(url_for("usuarios.novo_usuario"))

        if Usuario.query.filter_by(email=email).first():
            flash("Já existe um usuário com esse e-mail.", "danger")
            return redirect(url_for("usuarios.novo_usuario"))

        usuario = Usuario(
            nome=nome,
            email=email,
            senha=generate_password_hash(senha),
            tipo=tipo,
            ativo=True,
            clinica_id=int(clinica_id)
        )

        db.session.add(usuario)
        db.session.commit()

        if tipo in ["medico", "secretaria"]:
            flash(f"{tipo.capitalize()} criado com sucesso. Senha padrão: 123456", "success")
        else:
            flash("Usuário criado com sucesso.", "success")

        return redirect(url_for("usuarios.listar_usuarios"))

    return render_template("usuarios/form.html", clinicas=clinicas)


@usuarios_bp.route("/editar/<int:id>", methods=["GET", "POST"])
@login_required
def editar_usuario(id):
    usuario = Usuario.query.get_or_404(id)

    if current_user.tipo not in ["master", "admin"]:
        flash("Sem permissão.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if current_user.tipo != "master" and usuario.clinica_id != current_user.clinica_id:
        flash("Sem permissão para editar este usuário.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if usuario.tipo == "master":
        flash("O usuário master não pode ser editado por aqui.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if request.method == "POST":
        usuario.nome = request.form.get("nome", "").strip()
        usuario.email = request.form.get("email", "").strip().lower()
        usuario.tipo = request.form.get("tipo", usuario.tipo)

        nova_senha = request.form.get("senha", "").strip()
        if nova_senha:
            usuario.senha = generate_password_hash(nova_senha)

        db.session.commit()

        flash("Usuário atualizado com sucesso.", "success")
        return redirect(url_for("usuarios.listar_usuarios"))

    return render_template("usuarios/form.html", usuario=usuario, clinicas=[])


@usuarios_bp.route("/excluir/<int:id>")
@login_required
def excluir_usuario(id):
    usuario = Usuario.query.get_or_404(id)

    if current_user.tipo not in ["master", "admin"]:
        flash("Sem permissão.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if usuario.tipo == "master":
        flash("Não pode excluir o master.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if current_user.tipo != "master" and usuario.clinica_id != current_user.clinica_id:
        flash("Sem permissão para excluir este usuário.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    if usuario.id == current_user.id:
        flash("Você não pode excluir seu próprio usuário.", "danger")
        return redirect(url_for("usuarios.listar_usuarios"))

    db.session.delete(usuario)
    db.session.commit()

    flash("Usuário excluído com sucesso.", "success")
    return redirect(url_for("usuarios.listar_usuarios"))