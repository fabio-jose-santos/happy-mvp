"""Módulo Dados: tudo o que lê e grava na planilha do Google Sheets.

A planilha faz o papel dos sistemas da Ri Happy no MVP. Cada arquivo cuida de uma parte:

    conexao.py     -> abre a planilha com a conta robô e trata falhas de leitura/gravação
    candidatos.py  -> aba Candidatos (simula o Pandapé)
    agenda.py      -> aba Agenda (horários do gerente: listar, reservar, remarcar...)
    resumos.py     -> abas Resumos e Alertas (resumo da pré-entrevista, decisão e alertas)
    conversas.py   -> aba Conversas (uma conversa por candidato, como no WhatsApp)
    planilha.py    -> a classe Planilha, que junta todas as partes acima

Uso: planilha = Planilha(credenciais, planilha_id); planilha.horarios_livres() ...
Regra: este módulo não fala com a IA nem com as telas.
"""

from happy.dados.conexao import PlanilhaForaDoAr, PlanilhaIndisponivel
from happy.dados.planilha import Planilha

__all__ = ["Planilha", "PlanilhaForaDoAr", "PlanilhaIndisponivel"]
