"""Textos que aparecem nas telas (nomes amigáveis de status, etapas, alertas e campos)."""

from happy.status import (
    AGENDADA, AGUARDANDO_DECISAO, AGUARDANDO_PRE, CONVIDADO, EM_PRE, ENCAMINHADO, NAO_SEGUE,
)

NOME_DO_STATUS = {
    AGUARDANDO_PRE: "Aguardando pré-entrevista",
    EM_PRE: "Em pré-entrevista",
    AGUARDANDO_DECISAO: "Aguardando sua decisão",
    ENCAMINHADO: "Encaminhado para você (precisa de atenção)",
    CONVIDADO: "Convidado: escolhendo horário",
    AGENDADA: "Entrevista agendada",
    NAO_SEGUE: "Não seguirá no processo",
}

NOME_DA_ETAPA = {
    "pre_entrevista": "pré-entrevista",
    "aguardando": "aguardando a decisão do recrutador",
    "agendamento": "agendamento da entrevista",
    "agendado": "entrevista agendada",
    "retorno": "retorno ao candidato",
}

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

AVISO_ATENDIMENTO_HUMANO = (
    "🧑‍💼 Uma pessoa da equipe de Recrutamento & Seleção está acompanhando sua conversa "
    "e vai responder por aqui."
)
