"""Os status do candidato e as etapas da conversa: a "língua comum" entre os módulos.

O status fica na aba Candidatos da planilha e decide a etapa da conversa com a Happy.
Cada etapa tem as suas instruções em prompts/etapas/<etapa>.md.

    aguardando pre-entrevista / em pre-entrevista  -> pre_entrevista
    aguardando decisao do recrutador / encaminhado -> aguardando  (recrutador decide no painel)
    convidado para entrevista                      -> agendamento (Happy oferece os horários)
    entrevista agendada                            -> agendado    (Happy lembra e remarca)
    nao seguira no processo                        -> retorno     (Happy dá o retorno respeitoso)

Para criar um status novo: acrescente aqui, ligue a uma etapa em ETAPA_POR_STATUS e,
se for uma etapa nova, crie o arquivo dela em prompts/etapas/.
"""

AGUARDANDO_PRE = "aguardando pre-entrevista"
EM_PRE = "em pre-entrevista"
AGUARDANDO_DECISAO = "aguardando decisao do recrutador"
ENCAMINHADO = "encaminhado ao recrutador"
CONVIDADO = "convidado para entrevista"
AGENDADA = "entrevista agendada"
NAO_SEGUE = "nao seguira no processo"

STATUS_INICIAL = AGUARDANDO_PRE  # usado pelo botão "Reiniciar demonstração"

ETAPAS = ("pre_entrevista", "aguardando", "agendamento", "agendado", "retorno")

ETAPA_POR_STATUS = {
    AGUARDANDO_PRE: "pre_entrevista",
    EM_PRE: "pre_entrevista",
    AGUARDANDO_DECISAO: "aguardando",
    ENCAMINHADO: "aguardando",
    CONVIDADO: "agendamento",
    AGENDADA: "agendado",
    NAO_SEGUE: "retorno",
}

# Status em que o recrutador pode decidir pelo painel.
PODE_DECIDIR = (AGUARDANDO_DECISAO, ENCAMINHADO)


def normalizar_status(status: str) -> str:
    """Tira espaços e maiúsculas. Vazio vira "aguardando pre-entrevista"."""
    return (status or "").strip().lower() or AGUARDANDO_PRE


def etapa_do_status(status: str) -> str:
    return ETAPA_POR_STATUS.get(normalizar_status(status), "pre_entrevista")
