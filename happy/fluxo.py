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


ASSINATURA = "Um abraço,\nEquipe de Recrutamento & Seleção | Grupo Ri Happy"


def _limpar_motivo(motivo: str) -> str:
    """Deixa o motivo como uma frase: primeira letra maiúscula e um ponto só no fim."""
    motivo = (motivo or "").strip().rstrip(".!;, ")
    return f"{motivo[0].upper()}{motivo[1:]}." if motivo else ""


def email_simulado(nome: str, status: str, motivo: str = "", horario: dict = None):
    """Texto do e-mail que seria enviado ao candidato (no MVP, só aparece no painel).

    Devolve (assunto, corpo) ou None quando a etapa não envia e-mail.
    """
    status = normalizar_status(status)
    primeiro_nome = (nome or "").split(" ")[0]
    if status == CONVIDADO:
        return (
            "Ri Happy | Você foi convidado(a) para a próxima etapa! 🎉",
            f"Oi, {primeiro_nome}! Tudo bem?\n\n"
            f"Temos uma ótima notícia: o recrutador gostou de conhecer você na pré-entrevista e quer te "
            f"convidar para uma entrevista presencial com o gerente da loja.\n\n"
            f"Para escolher o dia e o horário que ficam melhores para você, é só acessar {LINK_DO_APP} "
            f"com o seu código e falar com a Happy. Leva menos de 2 minutos.\n\n"
            f"Estamos na torcida por você!\n\n{ASSINATURA}",
        )
    if status == AGENDADA and horario:
        from happy.planilha import dia_da_semana  # import aqui para não criar dependência circular

        dia = dia_da_semana(horario)
        return (
            "Ri Happy | Sua entrevista está confirmada",
            f"Oi, {primeiro_nome}!\n\n"
            f"Sua entrevista com o gerente está confirmada:\n"
            f"📅 {dia + ', ' if dia else ''}{horario.get('data')} às {horario.get('horario')}\n"
            f"📍 Loja Ri Happy do {horario.get('loja')}\n\n"
            f"Leve um documento com foto e, se puder, chegue uns 10 minutos antes. "
            f"Se precisar remarcar, é só falar com a Happy em {LINK_DO_APP}.\n\n"
            f"Boa entrevista!\n\n{ASSINATURA}",
        )
    if status == NAO_SEGUE:
        explicacao = _limpar_motivo(motivo)
        return (
            "Ri Happy | Retorno sobre o seu processo seletivo",
            f"Oi, {primeiro_nome}! Tudo bem?\n\n"
            f"Muito obrigada pelo seu tempo e pelo interesse em fazer parte do Grupo Ri Happy. "
            f"Foi bom conhecer um pouco da sua história.\n\n"
            f"Depois de analisar sua pré-entrevista com cuidado, o recrutador decidiu não seguir com a sua "
            f"candidatura para esta vaga. {explicacao}\n\n"
            f"Sabemos que esse não é o retorno que você esperava, e agradecemos muito a sua participação. "
            f"Desejamos muito sucesso na sua caminhada!\n\n{ASSINATURA}",
        )
    return None


NOME_DO_ALERTA = {
    "requisito_nao_atendido": "Requisito não atendido",
    "pedido_de_pessoa": "Pediu para falar com uma pessoa",
    "duvida_sem_resposta": "Dúvida sem resposta na FAQ",
    "caso_sensivel": "Caso sensível",
    "dados_pessoais": "Pedido sobre dados pessoais (LGPD)",
    "conversa_incompleta": "Conversa incompleta",
    "remarcar": "Pediu para remarcar a entrevista",
    "remarcou": "Remarcou a entrevista pela Happy (informativo)",
    "desistencia": "Desistiu da vaga",
    "sem_horario": "Nenhum horário serviu",
    "contestacao": "Pediu mais detalhes sobre a decisão",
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
