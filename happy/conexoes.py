"""Conexões usadas pelas duas telas (chat e painel): secrets, Gemini e planilha."""

import json
from pathlib import Path

import streamlit as st

from happy.agente import MODELO_PADRAO, MODELOS_RESERVA, Happy
from happy.planilha import Planilha


def ler_segredo(nome: str, padrao=None):
    try:
        return st.secrets.get(nome, padrao)
    except Exception:
        return padrao


@st.cache_resource(show_spinner=False)
def _conectar_planilha(credenciais_json: str, planilha_id: str, versao_do_codigo: float) -> Planilha:
    # versao_do_codigo muda sempre que happy/planilha.py é atualizado: assim a conexão guardada
    # na memória é refeita com o código novo (sem isso, apareceria "has no attribute ...").
    return Planilha(json.loads(credenciais_json), planilha_id)


def _versao_do_codigo() -> float:
    import happy.planilha

    return Path(happy.planilha.__file__).stat().st_mtime


def obter_planilha():
    """Devolve (planilha ou None, (ícone, situação, detalhe do erro)) para mostrar na tela."""
    planilha_id = ler_segredo("PLANILHA_ID")
    credenciais = ler_segredo("GCP_SERVICE_ACCOUNT_JSON")
    if not planilha_id or not credenciais:
        return None, ("⚪", "não configurada (usando dados de teste do código)", None)
    try:
        planilha = _conectar_planilha(credenciais.strip(), planilha_id.strip(), _versao_do_codigo())
        return planilha, ("✅", "conectada", None)
    except Exception as erro:
        return None, ("❌", "não conectou", f"{type(erro).__name__}: {erro}")


def criar_happy():
    """Cria a Happy com a chave do Gemini. Devolve None se a chave não estiver configurada."""
    api_key = ler_segredo("GEMINI_API_KEY")
    if not api_key:
        return None
    reservas = ler_segredo("GEMINI_MODELOS_RESERVA", ",".join(MODELOS_RESERVA))
    return Happy(
        api_key=api_key,
        modelo=ler_segredo("GEMINI_MODEL", MODELO_PADRAO),
        modelos_reserva=[m.strip() for m in reservas.split(",")],
    )
