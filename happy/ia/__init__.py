"""Módulo IA: tudo o que fala com o Gemini.

    prompts.py  -> monta o system prompt da Happy (RACE + guardrails) e o do resumo
    texto.py    -> cuida do texto das mensagens (marca [FIM], comandos #, transcrição)
    cliente.py  -> a classe Happy: envia ao Gemini, troca de modelo se precisar e gera o resumo
                   (e HappyForaDoAr, que simula o Gemini fora do ar no modo de teste)

Regra: este módulo não lê nem grava a planilha (isso é do módulo dados).
"""

from happy.ia.cliente import (
    MENSAGEM_INSTABILIDADE, MODELO_PADRAO, MODELOS_RESERVA, Happy, HappyForaDoAr, HappyIndisponivel,
)

__all__ = ["Happy", "HappyForaDoAr", "HappyIndisponivel", "MENSAGEM_INSTABILIDADE", "MODELO_PADRAO", "MODELOS_RESERVA"]
