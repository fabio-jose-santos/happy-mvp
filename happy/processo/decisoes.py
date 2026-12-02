"""As ações do recrutador no painel.

Cada função grava na planilha e devolve um aviso curto para mostrar na tela.
Quando recebe a Happy (happy=...), ela já escreve a mensagem da nova etapa na
conversa do candidato, como faria no WhatsApp. Se o Gemini falhar, a decisão
fica gravada mesmo assim e o chat gera a mensagem quando o candidato abrir.
"""

from happy.processo.conversa import enviar_mensagem_da_etapa
from happy.status import AGUARDANDO_DECISAO, CONVIDADO, NAO_SEGUE

OBSERVACAO_DE_CANCELAMENTO = (
    "o recrutador precisou cancelar o horário agendado; peça desculpas e ofereça novos horários"
)


def avisar_candidato(happy, planilha, candidato: dict, status: str, observacao: str = "") -> str:
    """A Happy escreve a mensagem da nova etapa na conversa. Devolve um complemento para o aviso."""
    if not happy:
        return " A Happy vai avisar quando o candidato abrir o chat."
    try:
        if not enviar_mensagem_da_etapa(happy, planilha, candidato, status, observacao):
            return " Você está atendendo esta conversa: escreva ao candidato na área da conversa."
        return " A Happy já mandou mensagem na conversa do candidato."
    except Exception as erro:
        print(f"[Painel] aviso ao candidato falhou: {type(erro).__name__}: {erro}", flush=True)
        return " A Happy vai avisar quando o candidato abrir o chat."


def convidar(planilha, candidato: dict, motivo: str = "", happy=None) -> str:
    planilha.registrar_decisao(candidato["codigo"], "convidar", motivo.strip())
    planilha.atualizar_status_candidato(candidato["codigo"], CONVIDADO)
    return f"{candidato['nome']} foi convidado(a) para a entrevista." + avisar_candidato(
        happy, planilha, candidato, CONVIDADO)


def nao_seguir(planilha, candidato: dict, motivo: str, happy=None) -> str:
    if not (motivo or "").strip():
        raise ValueError("Escreva o motivo antes de clicar em 'Não seguir'.")
    planilha.registrar_decisao(candidato["codigo"], "nao seguir", motivo.strip())
    planilha.atualizar_status_candidato(candidato["codigo"], NAO_SEGUE)
    return f"Decisão registrada para {candidato['nome']}." + avisar_candidato(happy, planilha, candidato, NAO_SEGUE)


def desfazer_decisao(planilha, candidato: dict) -> str:
    """Volta o candidato para "aguardando decisão". A mensagem já enviada continua na conversa."""
    planilha.registrar_decisao(candidato["codigo"], "pendente", "")
    planilha.atualizar_status_candidato(candidato["codigo"], AGUARDANDO_DECISAO)
    return f"Decisão de {candidato['nome']} desfeita."


def cancelar_agendamento(planilha, candidato: dict, happy=None) -> str:
    """Libera o horário; o candidato volta a escolher e a Happy pede desculpas e oferece outros."""
    planilha.cancelar_reserva(candidato["codigo"])
    return f"Agendamento de {candidato['nome']} cancelado e horário liberado." + avisar_candidato(
        happy, planilha, candidato, CONVIDADO, OBSERVACAO_DE_CANCELAMENTO)
