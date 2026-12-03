# Testes (`testes/`)

## Testes automáticos

Conferem, em menos de um segundo, se as regras continuam funcionando. Usam uma **planilha de mentira** e uma **Happy de mentira** (`conftest.py`), então não precisam de internet, da chave do Gemini nem da planilha real.

| Arquivo | O que testa |
|---|---|
| `test_arquitetura.py` | As regras entre os módulos (ex.: a IA não mexe na planilha) e se o prompt explica as mesmas ferramentas que a IA recebe |
| `test_ia.py` | A montagem do prompt em todas as etapas e o tratamento do texto |
| `test_dados.py` | Cada aba da planilha: agenda, horário disputado, remarcação, resumos, alertas, conversas e reinício |
| `test_processo.py` | Fim da pré-entrevista, conversa contínua, atendimento humano, decisões, ferramentas da IA e e-mails |
| `test_telas.py` | Se o chat e o painel abrem sem erro (precisa do Streamlit instalado) |

**Como rodar no computador** (na pasta principal do projeto):

```bash
pip install -r requirements-dev.txt
python -m pytest
```

O resultado esperado é algo como `50 passed` (no GitHub, `53 passed`, porque lá também rodam os testes das telas). Se aparecer `failed`, o nome do teste diz o que quebrou.

No GitHub, os testes rodam sozinhos a cada mudança (aba **Actions**).

## Testes com a IA de verdade (Fase 4)

O comportamento da Happy (tom, guardrails) depende do Gemini e é testado conversando com ela no site. O roteiro está em [`casos_limite.md`](casos_limite.md).
