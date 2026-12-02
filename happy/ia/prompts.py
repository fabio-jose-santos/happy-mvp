"""Monta os prompts da IA a partir dos arquivos da pasta prompts/.

O system prompt da Happy segue o framework RACE + guardrails (prompts/system_prompt.md):
- R (papel), E (expectativa) e os guardrails são fixos;
- A (ação) vem de prompts/etapas/<etapa>.md;
- C (contexto) recebe os dados do candidato e da vaga, a FAQ e as ferramentas da etapa.

Para mudar o comportamento da Happy, quase sempre basta editar os arquivos .md.
Explicação completa: docs/prompt_da_happy.md.
"""

from happy.arquivos import carregar_faq, carregar_vaga, ler
from happy.status import ETAPAS

# Ferramentas que a Happy pode usar em cada etapa. Precisa bater com o que
# happy/processo/ferramentas.py entrega para a IA (há um teste que confere).
_PEDIDOS = (
    "- registrar_pedido_ao_recrutador(tipo, descricao): use ANTES de dizer que vai avisar ou registrar "
    "algo para o recrutador (desistir, nenhum horário serve, contestar a decisão, falar com uma pessoa, "
    "dúvida sem resposta na FAQ, acessibilidade, pedido sobre os próprios dados, caso sensível). "
    "Descrição curta, sem dados sensíveis, um registro por pedido."
)
_LISTAR = "- listar_horarios_livres(): os horários livres do gerente, do mais próximo ao mais distante."
FERRAMENTAS_POR_ETAPA = {
    "pre_entrevista": (
        "Nenhuma. Nesta etapa você só conversa. O resumo e os alertas para o recrutador são gerados "
        "automaticamente ao final, então pode dizer que vai registrar uma informação para o recrutador."
    ),
    "aguardando": _PEDIDOS,
    "agendamento": "\n".join([
        _LISTAR,
        "- reservar_horario(data, horario): reserva o horário escolhido. Só confirme se devolver ok = true.",
        _PEDIDOS,
    ]),
    "agendado": "\n".join([
        _LISTAR,
        "- remarcar_horario(data, horario): troca a entrevista para o horário escolhido e libera o anterior. "
        "Só confirme se devolver ok = true.",
        _PEDIDOS,
    ]),
    "retorno": _PEDIDOS,
}


def montar_instrucoes(candidato: dict, etapa: str = "pre_entrevista", extras: dict = None) -> str:
    """Monta o system prompt da Happy para este candidato e esta etapa.

    extras: informações a mais para a etapa (ex.: horário agendado, motivo do recrutador).
    """
    if etapa not in ETAPAS:
        etapa = "pre_entrevista"
    vaga = carregar_vaga()
    nome = candidato.get("nome", "")
    linhas = [
        f"- Candidato(a): {nome}",
        f"- Primeiro nome: {nome.split()[0] if nome else ''}",
        f"- Vaga: {vaga['vaga']}",
        f"- Loja: {vaga['loja']} (na abertura, use: {vaga['loja_curta']})",
        f"- Contrato: {vaga['contrato']}",
        f"- Escala: {vaga['escala']}",
        f"- Requisitos: {' e '.join(vaga['requisitos'])}",
    ]
    linhas += [f"- {campo}: {valor}" for campo, valor in (extras or {}).items() if valor]
    return (
        ler("prompts/system_prompt.md")
        .replace("{{DADOS_DA_CONVERSA}}", "\n".join(linhas))
        .replace("{{FAQ}}", carregar_faq())
        .replace("{{ETAPA}}", ler(f"prompts/etapas/{etapa}.md").strip())
        .replace("{{FERRAMENTAS}}", FERRAMENTAS_POR_ETAPA[etapa])
    )


def instrucoes_do_resumo() -> str:
    """O prompt do resumo para o recrutador (prompts/resumo_prompt.md), com os requisitos da vaga."""
    requisitos = " e ".join(carregar_vaga()["requisitos"])
    return ler("prompts/resumo_prompt.md").replace("{{REQUISITOS}}", requisitos)


def modelo_do_resumo():
    """Formato fixo do resumo: o Gemini devolve exatamente estes campos (validados pelo pydantic)."""
    from pydantic import BaseModel

    class Alerta(BaseModel):
        tipo: str
        descricao: str

    class ResumoPreEntrevista(BaseModel):
        escala_6x1: str
        ensino_medio: str
        localizacao: str
        experiencia: str
        exemplo_cliente: str
        motivacao: str
        pretensao: str
        duvidas: str
        alertas: list[Alerta]

    return ResumoPreEntrevista
