"""A conversa contínua por candidato, como no WhatsApp.

Toda a conversa fica salva na aba Conversas. Quando o candidato volta, vê o
histórico e a Happy continua de onde parou. Três "pessoas" escrevem nela:
- o candidato (pelo chat);
- a Happy (pelo chat, ou pelo painel logo depois da decisão do recrutador);
- a recrutadora, quando assume a conversa pelo painel (a Happy fica em pausa).

Cada mensagem tem um id. Na hora de salvar, o que já está na planilha é juntado
com o que está na tela, para uma mensagem nunca apagar a outra.
"""

import uuid
from datetime import datetime

from happy.datas import FUSO, agora, dia_da_semana
from happy.ia.prompts import montar_instrucoes
from happy.ia.texto import separar_marca_fim, transcrever
from happy.status import EM_PRE, etapa_do_status


# ---------------------------------------------------------------- mensagens
def nova_mensagem(role: str, texto: str, **extras) -> dict:
    """Cria uma mensagem com id e horário. role: "user" (candidato) ou "model" (Happy ou recrutadora)."""
    return {
        "id": uuid.uuid4().hex[:10],
        "ts": datetime.now(FUSO).isoformat(timespec="microseconds"),
        "quando": agora(),
        "role": role,
        "texto": texto,
        **extras,
    }


def mensagem_iniciar() -> dict:
    """Mensagem interna (não aparece na tela) que pede à Happy a primeira mensagem da etapa."""
    return nova_mensagem("user", "#INICIAR", oculta=True)


def visiveis(historico: list) -> list:
    return [m for m in historico if not m.get("oculta")]


def aguardando_resposta_da_equipe(conversa) -> bool:
    """A recrutadora assumiu e a última mensagem é do candidato."""
    if not conversa or conversa["atendimento"] != "humano":
        return False
    mensagens = visiveis(conversa["historico"])
    return bool(mensagens) and mensagens[-1]["role"] == "user"


def _chave(mensagem: dict):
    return mensagem.get("id") or (mensagem.get("role"), mensagem.get("texto"), mensagem.get("quando"))


def mesclar(da_planilha: list, da_tela: list) -> list:
    """Junta as duas versões da conversa sem perder nem repetir mensagens, em ordem de horário."""
    juntas, vistas = [], set()
    for mensagem in list(da_planilha) + list(da_tela):
        chave = _chave(mensagem)
        if chave not in vistas:
            vistas.add(chave)
            juntas.append(mensagem)
    if not all(m.get("ts") for m in juntas):
        return juntas  # conversa antiga, sem horário exato: mantém a ordem
    return [m for _, m in sorted(enumerate(juntas), key=lambda par: (par[1]["ts"], par[0]))]


# ---------------------------------------------------------------- planilha
def salvar(planilha, candidato: dict, etapa: str, historico: list):
    """Salva a conversa juntando com o que já está na planilha. Devolve (linha, conversa_completa)."""
    existente = planilha.carregar_conversa(candidato["codigo"])
    completa = mesclar(existente["historico"], historico) if existente else list(historico)
    linha = planilha.salvar_conversa(
        existente["linha"] if existente else None, candidato["codigo"], etapa, completa,
        transcrever(completa, candidato["nome"]),
    )
    return linha, completa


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


def abrir_conversa(planilha, candidato: dict, ao_falhar=None) -> dict:
    """Prepara a conversa para a tela: {"etapa", "extras", "historico", "atendimento"}.

    Se a etapa mudou desde a última mensagem (ou é a primeira conversa), põe no fim o
    pedido interno para a Happy mandar a primeira mensagem da etapa.
    Se a planilha falhar, abre uma conversa nova (e avisa por ao_falhar).
    """
    etapa = etapa_do_status(candidato.get("status", ""))
    extras, conversa = {}, None
    if planilha:
        try:
            if etapa == "pre_entrevista":
                planilha.atualizar_status_candidato(candidato["codigo"], EM_PRE)
            extras = extras_da_etapa(planilha, candidato, etapa)
            conversa = planilha.carregar_conversa(candidato["codigo"])
        except Exception as erro:
            if ao_falhar:
                ao_falhar(erro, "Planilha (abrir conversa)")
    historico = list(conversa["historico"]) if conversa else []
    atendimento = conversa["atendimento"] if conversa else "happy"
    if atendimento == "happy" and (not historico or conversa.get("etapa") != etapa):
        historico.append(mensagem_iniciar())
    return {"etapa": etapa, "extras": extras, "historico": historico, "atendimento": atendimento}


def verificar_novidades(planilha, codigo: str, etapa: str, atendimento: str, historico: list):
    """Confere (com uma leitura só) se houve decisão, mudança de atendimento ou mensagem nova.

    Devolve o candidato atualizado se houve novidade, ou None.
    """
    dados = planilha.ler_tudo(("Candidatos", "Conversas"))
    codigo = codigo.upper()
    atual = next((c for c in dados["Candidatos"] if c.get("codigo", "").upper() == codigo), None)
    if not atual:
        return None
    conversa = planilha.carregar_conversa(codigo, dados["Conversas"])
    mudou_etapa = etapa_do_status(atual.get("status")) != etapa
    mudou_atendimento = bool(conversa) and conversa["atendimento"] != atendimento
    ids_na_tela = {m.get("id") for m in historico}
    mensagem_nova = bool(conversa) and any(m.get("id") and m["id"] not in ids_na_tela for m in conversa["historico"])
    return atual if (mudou_etapa or mudou_atendimento or mensagem_nova) else None


# ---------------------------------------------------------------- mensagens enviadas pelo painel
def enviar_mensagem_da_etapa(happy, planilha, candidato: dict, status: str, observacao: str = "") -> bool:
    """A Happy escreve, na conversa do candidato, a primeira mensagem da etapa nova.

    Usado pelo painel logo depois da decisão do recrutador. Devolve False (sem enviar) se a
    recrutadora assumiu a conversa: nesse caso, quem avisa é ela.
    """
    etapa = etapa_do_status(status)
    conversa = planilha.carregar_conversa(candidato["codigo"])
    if conversa and conversa["atendimento"] == "humano":
        return False
    historico = (conversa["historico"] if conversa else []) + [mensagem_iniciar()]
    extras = extras_da_etapa(planilha, candidato, etapa)
    if observacao:
        extras["Observação do recrutador para esta mensagem"] = observacao
    texto, _ = separar_marca_fim(happy.responder(montar_instrucoes(candidato, etapa, extras), historico))
    historico.append(nova_mensagem("model", texto, proativa=True))
    salvar(planilha, candidato, etapa, historico)
    return True


def enviar_mensagem_do_recrutador(planilha, candidato: dict, texto: str) -> None:
    """A recrutadora escreve na conversa. Isso pausa a Happy até ela devolver o atendimento."""
    conversa = planilha.carregar_conversa(candidato["codigo"])
    etapa = conversa["etapa"] if conversa else etapa_do_status(candidato.get("status"))
    historico = (conversa["historico"] if conversa else []) + [nova_mensagem("model", texto.strip(), autor="recrutador")]
    linha, _ = salvar(planilha, candidato, etapa, historico)
    planilha.definir_atendimento(linha, "humano")


def mudar_atendimento(planilha, candidato: dict, modo: str) -> None:
    """Assume ("humano") ou devolve para a Happy ("happy") a conversa do candidato."""
    conversa = planilha.carregar_conversa(candidato["codigo"])
    etapa_atual = etapa_do_status(candidato.get("status"))
    linha = conversa["linha"] if conversa else salvar(planilha, candidato, etapa_atual, [])[0]
    # Ao devolver para a Happy, ela segue da etapa atual sem repetir a abertura (a recrutadora já conversou).
    planilha.definir_atendimento(linha, modo, etapa_atual if modo == "happy" else None)
