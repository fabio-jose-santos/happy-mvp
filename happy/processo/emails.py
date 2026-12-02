"""Os e-mails ao candidato. No MVP eles são simulados: o texto aparece no painel."""

from happy.datas import dia_da_semana
from happy.status import AGENDADA, CONVIDADO, NAO_SEGUE, normalizar_status

LINK_DO_APP = "https://contrata-happy.streamlit.app/"
ASSINATURA = "Um abraço,\nEquipe de Recrutamento & Seleção | Grupo Ri Happy"


def limpar_motivo(motivo: str) -> str:
    """Deixa o motivo como uma frase: primeira letra maiúscula e um ponto só no fim."""
    motivo = (motivo or "").strip().rstrip(".!;, ")
    return f"{motivo[0].upper()}{motivo[1:]}." if motivo else ""


def email_simulado(nome: str, status: str, motivo: str = "", horario: dict = None):
    """Devolve (assunto, corpo) do e-mail da etapa, ou None quando a etapa não envia e-mail."""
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
        return (
            "Ri Happy | Retorno sobre o seu processo seletivo",
            f"Oi, {primeiro_nome}! Tudo bem?\n\n"
            f"Muito obrigada pelo seu tempo e pelo interesse em fazer parte do Grupo Ri Happy. "
            f"Foi bom conhecer um pouco da sua história.\n\n"
            f"Depois de analisar sua pré-entrevista com cuidado, o recrutador decidiu não seguir com a sua "
            f"candidatura para esta vaga. {limpar_motivo(motivo)}\n\n"
            f"Sabemos que esse não é o retorno que você esperava, e agradecemos muito a sua participação. "
            f"Desejamos muito sucesso na sua caminhada!\n\n{ASSINATURA}",
        )
    return None
