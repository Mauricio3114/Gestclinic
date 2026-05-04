from urllib.parse import quote


def limpar_telefone(telefone):
    if not telefone:
        return ""

    numeros = "".join(filter(str.isdigit, telefone))

    if numeros.startswith("55"):
        return numeros

    return "55" + numeros


def gerar_link_whatsapp(telefone, mensagem):
    telefone_limpo = limpar_telefone(telefone)

    if not telefone_limpo:
        return None

    mensagem_codificada = quote(mensagem)

    return f"https://wa.me/{telefone_limpo}?text={mensagem_codificada}"


def mensagem_consulta(paciente_nome, data_hora, tipo, link_video=None):
    data = data_hora.strftime("%d/%m/%Y")
    hora = data_hora.strftime("%H:%M")

    if tipo == "online":
        return f"""Olá {paciente_nome} 👋

Sua consulta foi agendada com sucesso.

📅 Data: {data}
⏰ Horário: {hora}
📍 Tipo: Online / Teleconsulta

👉 Link da consulta:
{link_video}

Até breve!"""

    return f"""Olá {paciente_nome} 👋

Sua consulta foi agendada com sucesso.

📅 Data: {data}
⏰ Horário: {hora}
📍 Tipo: Presencial

Até breve!"""