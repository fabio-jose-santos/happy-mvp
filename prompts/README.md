# Prompts (`prompts/`)

As instruções da IA, em texto. Mudar estes arquivos muda o comportamento da Happy **sem mexer em código**.

| Arquivo | O que é |
|---|---|
| `system_prompt.md` | O prompt principal da Happy, no formato RACE (Papel, Ação, Contexto, Expectativa) + guardrails |
| `etapas/*.md` | A parte "Ação" de cada etapa: pré-entrevista, aguardando, agendamento, agendado e retorno |
| `resumo_prompt.md` | O prompt que transforma a conversa no resumo para o recrutador |

Os campos entre chaves duplas (como `{{FAQ}}`) são preenchidos pelo código (`happy/ia/prompts.py`). Não apague esses campos. Explicação completa: [`docs/prompt_da_happy.md`](../docs/prompt_da_happy.md).
