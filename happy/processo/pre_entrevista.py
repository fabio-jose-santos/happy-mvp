"""O que acontece quando a pré-entrevista termina.

1. A IA gera o resumo (happy/ia/cliente.py -> gerar_resumo).
2. Aqui o resumo é organizado: os alertas viram texto e, se a IA esquecer, o
   requisito não atendido vira alerta mesmo assim (garantia pelo código).
3. O resumo e os alertas vão para a planilha e o status do candidato muda.
"""

from happy.status import AGUARDANDO_DECISAO, ENCAMINHADO

# Alertas que fazem o candidato ir para "encaminhado ao recrutador" (precisa de atenção).
TIPOS_QUE_ENCAMINHAM = ("pedido_de_pessoa", "caso_sensivel")
REQUISITOS = (("escala_6x1", "escala 6x1"), ("ensino_medio", "ensino médio completo"))


def organizar_resumo(resumo_da_ia: dict):
    """Devolve (resumo pronto para a planilha, lista de alertas)."""
    resumo = dict(resumo_da_ia)
    alertas = list(resumo.pop("alertas", []) or [])
    for campo, nome in REQUISITOS:
        nao_atende = str(resumo.get(campo, "")).lower() == "não atendido"
        ja_tem_alerta = any(
            a.get("tipo") == "requisito_nao_atendido" and nome.split()[0] in a.get("descricao", "").lower()
            for a in alertas
        )
        if nao_atende and not ja_tem_alerta:
            alertas.append({"tipo": "requisito_nao_atendido", "descricao": f"Candidato não atende: {nome}"})
    resumo["alertas"] = "; ".join(f"{a['tipo']}: {a['descricao']}" for a in alertas) or "nenhum"
    return resumo, alertas


def status_depois_da_pre_entrevista(alertas: list) -> str:
    if any(a.get("tipo") in TIPOS_QUE_ENCAMINHAM for a in alertas):
        return ENCAMINHADO
    return AGUARDANDO_DECISAO


def concluir_pre_entrevista(planilha, codigo: str, resumo_da_ia: dict) -> dict:
    """Organiza o resumo, grava na planilha (se houver) e devolve a prévia para o painel."""
    resumo, alertas = organizar_resumo(resumo_da_ia)
    if planilha:
        planilha.salvar_resumo(codigo, resumo)
        for alerta in alertas:
            planilha.registrar_alerta(codigo, alerta["tipo"], alerta["descricao"])
        planilha.atualizar_status_candidato(codigo, status_depois_da_pre_entrevista(alertas))
    return {**resumo, "lista_alertas": alertas}
