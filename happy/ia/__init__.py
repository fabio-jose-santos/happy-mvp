"""Módulo IA: tudo o que fala com o Gemini.

    prompts.py  -> monta o system prompt da Happy (RACE + guardrails) e o do resumo
    texto.py    -> cuida do texto das mensagens (marca [FIM], comandos #, transcrição)
    cliente.py  -> a classe Happy: envia ao Gemini, troca de modelo se precisar e gera o resumo

Regra: este módulo não lê nem grava a planilha (isso é do módulo dados).
"""

from happy.ia.cliente import MENSAGEM_INSTABILIDADE, MODELO_PADRAO, MODELOS_RESERVA, Happy, HappyIndisponivel

__all__ = ["Happy", "HappyIndisponivel", "MENSAGEM_INSTABILIDADE", "MODELO_PADRAO", "MODELOS_RESERVA"]
