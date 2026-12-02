"""As etapas do processo e os textos fixos (e-mails simulados).

O status do candidato na aba Candidatos decide em que etapa ele está, e cada
etapa tem as suas instruções em prompts/etapas/.

    aguardando pre-entrevista / em pre-entrevista  -> pre_entrevista
    aguardando decisao do recrutador / encaminhado -> aguardando  (recrutador decide no painel)
    convidado para entrevista                      -> agendamento (Happy oferece os horários)
    entrevista agendada                            -> agendado
    nao seguira no processo                        -> retorno     (Happy dá o retorno respeitoso)
"""

LINK_DO_APP = "https://contrata-happy.streamlit.app/"

AGUARDANDO_PRE = "aguardando pre-entrevista"
EM_PRE = "em pre-entrevista"
AGUARDANDO_DECISAO = "aguardando decisao do recrutador"
ENCAMINHADO = "encaminhado ao recrutador"
CONVIDADO = "convidado para entrevista"
AGENDADA = "entrevista agendada"
NAO_SEGUE = "nao seguira no processo"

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

NOME_DO_STATUS = {
    AGUARDANDO_PRE: "Aguardando pré-entrevista",
    EM_PRE: "Em pré-entrevista",
    AGUARDANDO_DECISAO: "Aguardando sua decisão",
    ENCAMINHADO: "Encaminhado para você (precisa de atenção)",
    CONVIDADO: "Convidado: escolhendo horário",
    AGENDADA: "Entrevista agendada",
    NAO_SEGUE: "Não seguirá no processo",
}


def normalizar_status(status: str) -> str:
    return (status or "").strip().lower() or AGUARDANDO_PRE


def etapa_do_status(status: str) -> str:
    return ETAPA_POR_STATUS.get(normalizar_status(status), "pre_entrevista")


def email_simulado(nome: str, status: str, motivo: str = "", horario: dict = None):
    """Texto do e-mail que seria enviado ao candidato (no MVP, só aparece no painel).

    Devolve (assunto, corpo) ou None quando a etapa não envia e-mail.
    """
    status = normalizar_status(status)
    primeiro_nome = (nome or "").split(" ")[0]
    if status == CONVIDADO:
        return (
            "Ri Happy | Você foi convidado(a) para a entrevista",
            f"Olá, {primeiro_nome}! O recrutador analisou sua pré-entrevista e convidou você para "
            f"uma entrevista presencial com o gerente da loja. Para escolher o melhor horário, "
            f"acesse {LINK_DO_APP} com o seu código e fale com a Happy.",
        )
    if status == AGENDADA and horario:
        return (
            "Ri Happy | Entrevista confirmada",
            f"Olá, {primeiro_nome}! Sua entrevista com o gerente está confirmada para "
            f"{horario.get('data')} às {horario.get('horario')}, na loja Ri Happy do {horario.get('loja')}. "
            f"Leve um documento com foto. Se precisar remarcar, fale com a Happy em {LINK_DO_APP}.",
        )
    if status == NAO_SEGUE:
        return (
            "Ri Happy | Retorno sobre o processo seletivo",
            f"Olá, {primeiro_nome}. Agradecemos muito sua participação no processo seletivo do Grupo Ri Happy. "
            f"Nesta vaga, o processo não vai seguir. Motivo informado pelo recrutador: {motivo or 'não informado'}. "
            f"Desejamos sucesso na sua caminhada.",
        )
    return None


NOME_DO_ALERTA = {
    "requisito_nao_atendido": "Requisito não atendido",
    "pedido_de_pessoa": "Pediu para falar com uma pessoa",
    "duvida_sem_resposta": "Dúvida sem resposta na FAQ",
    "caso_sensivel": "Caso sensível",
    "dados_pessoais": "Pedido sobre dados pessoais (LGPD)",
    "conversa_incompleta": "Conversa incompleta",
}

# Campos do resumo, na ordem em que aparecem no painel.
CAMPOS_DO_RESUMO = [
    ("escala_6x1", "Escala 6x1"),
    ("ensino_medio", "Ensino médio completo"),
    ("localizacao", "Onde mora / deslocamento"),
    ("experiencia", "Experiência e metas"),
    ("exemplo_cliente", "Exemplo com cliente"),
    ("motivacao", "Motivação"),
    ("pretensao", "Pretensão salarial"),
    ("duvidas", "Dúvidas"),
]
