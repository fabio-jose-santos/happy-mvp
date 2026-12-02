# Módulo IA (`happy/ia/`)

Tudo o que fala com o **Gemini**. Não lê nem grava a planilha.

| Arquivo | O que faz |
|---|---|
| `prompts.py` | Monta o system prompt da Happy (RACE + guardrails) juntando `prompts/`, `conhecimento/` e os dados do candidato. Também guarda `FERRAMENTAS_POR_ETAPA`, o texto que explica as ferramentas para a IA, e o formato fixo do resumo. |
| `texto.py` | Cuida do texto: tira a marca `[FIM]`, remove o `#` que o candidato digitar, transcreve a conversa e marca as mensagens da recrutadora. |
| `cliente.py` | A classe `Happy`: envia ao Gemini, tenta os modelos reserva quando há sobrecarga e gera o resumo da pré-entrevista. |

Para mudar o comportamento da Happy, quase sempre basta editar os arquivos `.md` da pasta `prompts/` (ver [`docs/prompt_da_happy.md`](../../docs/prompt_da_happy.md)).
