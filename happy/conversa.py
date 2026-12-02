"""Uma conversa contínua por candidato, como no WhatsApp.

Toda a conversa fica salva na aba Conversas. Quando o candidato volta, ele vê o
histórico e a Happy continua de onde parou. Quando o recrutador decide no painel,
a Happy já escreve a mensagem da nova etapa nessa mesma conversa (aviso
proativo): o candidato vê a mensagem assim que abrir o chat, ou na hora, se o
chat estiver aberto.
"""

from happy import fluxo
from happy.agente import montar_instrucoes, separar_marca_fim, transcrever
from happy.planilha import agora, dia_da_semana

MENSAGEM_INICIAR = {"role": "user", "texto": "#INICIAR", "oculta": True}


def extras_da_etapa(planilha, candidato: dict, etapa: str) -> dict:
    """Informações a mais que a Happy precisa em cada etapa (horário agendado, motivo do recrutador)."""
    extras = {}
    if not planilha:
        return extras
    if etapa == "agendado":
        h = planilha.horario_do_candidato(candidato["codigo"])
        if h:
            extras["Entrevista agendada"] = (
                f"{dia_da_semana(h)}, {h['data']} às {h['horario']}, com o gerente da loja Ri Happy do {h['loja']}"
            )
    elif etapa == "retorno":
        resumo = planilha.resumo_do_candidato(candidato["codigo"]) or {}
        extras["Motivo informado pelo recrutador"] = resumo.get("motivo_decisao") or "não informado"
    return extras


def salvar(planilha, linha, candidato: dict, etapa: str, historico: list) -> int:
    return planilha.salvar_conversa(
        linha, candidato["codigo"], etapa, historico, transcrever(historico, candidato["nome"])
    )


def enviar_mensagem_da_etapa(happy, planilha, candidato: dict, status: str, observacao: str = "") -> str:
    """A Happy escreve, na conversa do candidato, a primeira mensagem da etapa nova.

    Usado pelo painel logo depois da decisão do recrutador. Devolve o texto enviado.
    Se falhar, não tem problema: o chat gera a mensagem quando o candidato abrir.
    """
    etapa = fluxo.etapa_do_status(status)
    conversa = planilha.carregar_conversa(candidato["codigo"]) or {"linha": None, "historico": []}
    historico = conversa["historico"] + [dict(MENSAGEM_INICIAR)]
    extras = extras_da_etapa(planilha, candidato, etapa)
    if observacao:
        extras["Observação do recrutador para esta mensagem"] = observacao
    instrucoes = montar_instrucoes(candidato, etapa, extras)
    texto, _ = separar_marca_fim(happy.responder(instrucoes, historico))
    historico.append({"role": "model", "texto": texto, "quando": agora(), "proativa": True})
    salvar(planilha, conversa["linha"], candidato, etapa, historico)
    return texto
