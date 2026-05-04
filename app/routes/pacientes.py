import csv
from io import TextIOWrapper
from datetime import datetime

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from openpyxl import load_workbook

from app import db
from app.models.paciente import Paciente
from app.models.clinica import Clinica

pacientes_bp = Blueprint("pacientes", __name__, url_prefix="/pacientes")


def normalizar_coluna(nome):
    if not nome:
        return ""
    return str(nome).strip().lower().replace(" ", "_").replace("-", "_")


def pegar_valor(linha, nomes_possiveis):
    for nome in nomes_possiveis:
        if nome in linha and linha[nome]:
            return str(linha[nome]).strip()
    return ""


def limpar_telefone(telefone):
    return "".join(filter(str.isdigit, telefone or ""))


@pacientes_bp.route("/")
@login_required
def listar_pacientes():
    if current_user.tipo == "master":
        pacientes = Paciente.query.order_by(Paciente.id.desc()).all()
    else:
        pacientes = Paciente.query.filter_by(
            clinica_id=current_user.clinica_id
        ).order_by(Paciente.id.desc()).all()

    return render_template("pacientes/index.html", pacientes=pacientes)


@pacientes_bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo_paciente():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        telefone = request.form.get("telefone", "").strip()
        cpf = request.form.get("cpf", "").strip()

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not nome:
            flash("Informe o nome do paciente.", "danger")
            return redirect(url_for("pacientes.novo_paciente"))

        if not clinica_id:
            flash("Clínica não identificada.", "danger")
            return redirect(url_for("pacientes.novo_paciente"))

        existente = None

        if telefone:
            existente = Paciente.query.filter_by(
                telefone=telefone,
                clinica_id=int(clinica_id)
            ).first()

        if existente:
            flash("Paciente já cadastrado com esse telefone.", "warning")
            return redirect(url_for("pacientes.listar_pacientes"))

        paciente = Paciente(
            nome=nome,
            telefone=telefone,
            cpf=cpf,
            clinica_id=int(clinica_id)
        )

        db.session.add(paciente)
        db.session.commit()

        flash("Paciente cadastrado com sucesso.", "success")
        return redirect(url_for("pacientes.listar_pacientes"))

    clinicas = Clinica.query.order_by(Clinica.nome.asc()).all() if current_user.tipo == "master" else []
    return render_template("pacientes/form.html", clinicas=clinicas)


@pacientes_bp.route("/importar", methods=["GET", "POST"])
@login_required
def importar_pacientes():
    if current_user.tipo == "master":
        clinicas = Clinica.query.order_by(Clinica.nome.asc()).all()
    else:
        clinicas = []

    if request.method == "POST":
        arquivo = request.files.get("arquivo")

        if current_user.tipo == "master":
            clinica_id = request.form.get("clinica_id")
        else:
            clinica_id = current_user.clinica_id

        if not clinica_id:
            flash("Selecione a clínica para importar os pacientes.", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        if not arquivo or arquivo.filename == "":
            flash("Selecione um arquivo Excel ou CSV.", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        nome_arquivo = arquivo.filename.lower()
        linhas = []

        try:
            if nome_arquivo.endswith(".csv"):
                stream = TextIOWrapper(arquivo.stream, encoding="utf-8-sig")
                leitor = csv.DictReader(stream)

                for row in leitor:
                    linhas.append({normalizar_coluna(k): v for k, v in row.items()})

            elif nome_arquivo.endswith(".xlsx"):
                workbook = load_workbook(arquivo, data_only=True)
                sheet = workbook.active

                cabecalhos = []
                for cell in sheet[1]:
                    cabecalhos.append(normalizar_coluna(cell.value))

                for row in sheet.iter_rows(min_row=2, values_only=True):
                    linha = {}
                    for index, valor in enumerate(row):
                        if index < len(cabecalhos):
                            linha[cabecalhos[index]] = valor
                    linhas.append(linha)

            else:
                flash("Formato inválido. Use .xlsx ou .csv.", "danger")
                return redirect(url_for("pacientes.importar_pacientes"))

        except Exception as erro:
            flash(f"Erro ao ler arquivo: {erro}", "danger")
            return redirect(url_for("pacientes.importar_pacientes"))

        importados = 0
        ignorados = 0

        for linha in linhas:
            nome = pegar_valor(linha, ["nome", "paciente", "nome_completo", "cliente"])
            telefone = pegar_valor(linha, ["telefone", "celular", "whatsapp", "fone"])
            cpf = pegar_valor(linha, ["cpf", "documento"])
            email = pegar_valor(linha, ["email", "e_mail"])
            endereco = pegar_valor(linha, ["endereco", "endereço", "rua"])
            cidade = pegar_valor(linha, ["cidade"])
            estado = pegar_valor(linha, ["estado", "uf"])

            telefone = limpar_telefone(telefone)

            if not nome:
                ignorados += 1
                continue

            existente = None

            if telefone:
                existente = Paciente.query.filter_by(
                    telefone=telefone,
                    clinica_id=int(clinica_id)
                ).first()

            if not existente and cpf:
                existente = Paciente.query.filter_by(
                    cpf=cpf,
                    clinica_id=int(clinica_id)
                ).first()

            if existente:
                ignorados += 1
                continue

            paciente = Paciente(
                nome=nome,
                telefone=telefone,
                cpf=cpf,
                email=email,
                endereco=endereco,
                cidade=cidade,
                estado=estado[:2].upper() if estado else None,
                clinica_id=int(clinica_id)
            )

            db.session.add(paciente)
            importados += 1

        db.session.commit()

        flash(f"Importação concluída: {importados} pacientes importados e {ignorados} ignorados.", "success")
        return redirect(url_for("pacientes.listar_pacientes"))

    return render_template("pacientes/importar.html", clinicas=clinicas)