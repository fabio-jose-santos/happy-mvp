"""Lê os arquivos de texto do projeto: prompts/ e conhecimento/.

Para mudar a vaga, a FAQ ou os candidatos de teste, edite os arquivos da pasta
conhecimento/ (não precisa mexer em código).
"""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent  # a pasta principal do projeto


def ler(caminho_relativo: str) -> str:
    """Lê um arquivo de texto a partir da pasta principal (ex.: "prompts/system_prompt.md")."""
    return (RAIZ / caminho_relativo).read_text(encoding="utf-8")


def carregar_vaga() -> dict:
    """Dados da vaga (conhecimento/vaga.json)."""
    return json.loads(ler("conhecimento/vaga.json"))


def carregar_faq() -> str:
    """FAQ oficial (conhecimento/faq.md)."""
    return ler("conhecimento/faq.md").strip()


def carregar_candidatos_de_teste() -> list:
    """Candidatos fictícios usados quando a planilha não está configurada (conhecimento/candidatos.json)."""
    return json.loads(ler("conhecimento/candidatos.json"))


def buscar_candidato_de_teste(codigo: str):
    """Devolve o candidato de teste pelo código (ex.: ANA-001) ou None se não existir."""
    codigo = (codigo or "").strip().upper()
    return next((c for c in carregar_candidatos_de_teste() if c["codigo"] == codigo), None)
