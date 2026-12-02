"""Confere as regras entre os módulos. Se alguém misturar as partes, este teste avisa.

    happy/ (tudo)      -> nunca usa o Streamlit (as telas ficam em telas/)
    happy/ia/          -> não usa happy/dados nem happy/processo
    happy/dados/       -> não usa happy/ia nem happy/processo
    arquivos, datas, status -> não usam nenhum módulo do projeto
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

PROIBIDOS = {
    "happy": ["streamlit"],
    "happy/ia": ["streamlit", "happy.dados", "happy.processo"],
    "happy/dados": ["streamlit", "happy.ia", "happy.processo"],
}
BASE = ["happy/arquivos.py", "happy/datas.py", "happy/status.py"]


def importacoes(arquivo: Path) -> set:
    nomes = set()
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes.update(alias.name for alias in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module)
    return nomes


def test_cada_modulo_so_usa_o_que_pode():
    problemas = []
    for pasta, proibidos in PROIBIDOS.items():
        for arquivo in (RAIZ / pasta).rglob("*.py"):
            for nome in importacoes(arquivo):
                if any(nome == p or nome.startswith(p + ".") for p in proibidos):
                    problemas.append(f"{arquivo.relative_to(RAIZ)} importa {nome}")
    assert not problemas, "Regra de módulos quebrada:\n" + "\n".join(problemas)


def test_arquivos_base_nao_dependem_de_ninguem():
    for caminho in BASE:
        usados = [n for n in importacoes(RAIZ / caminho) if n.startswith("happy")]
        assert not usados, f"{caminho} não deve importar {usados}"


def test_toda_etapa_tem_arquivo_de_prompt():
    from happy.status import ETAPA_POR_STATUS, ETAPAS

    assert set(ETAPA_POR_STATUS.values()) <= set(ETAPAS)
    for etapa in ETAPAS:
        assert (RAIZ / "prompts" / "etapas" / f"{etapa}.md").exists(), f"falta prompts/etapas/{etapa}.md"


def test_ferramentas_explicadas_sao_as_ferramentas_entregues(planilha):
    """O texto das ferramentas no prompt precisa bater com as funções que a IA recebe."""
    from happy.ia.prompts import FERRAMENTAS_POR_ETAPA
    from happy.processo.ferramentas import EstadoDasFerramentas, criar_ferramentas
    from happy.status import ETAPAS

    for etapa in ETAPAS:
        funcoes = criar_ferramentas(planilha, "ANA-001", etapa, EstadoDasFerramentas()) or []
        nomes = {f.__name__ for f in funcoes}
        texto = FERRAMENTAS_POR_ETAPA[etapa]
        citadas = {nome for nome in ("registrar_pedido_ao_recrutador", "listar_horarios_livres",
                                     "reservar_horario", "remarcar_horario") if nome in texto}
        assert nomes == citadas, f"etapa {etapa}: entregues {nomes}, explicadas {citadas}"
