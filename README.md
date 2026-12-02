# Contrata Happy: MVP da Happy

Assistente virtual de pré-entrevista do Grupo Ri Happy, desenvolvida pelo grupo **Happy Hire** (turma 1TAGOR) no Enterprise Challenge FIAP + Ri Happy.

> Protótipo acadêmico. Todos os dados usados são fictícios.

## Objetivo

Depois que o recrutador aprova um currículo, a Happy faz a pré-entrevista pelo chat, tira dúvidas com a FAQ oficial e gera um resumo. O recrutador decide quem segue, e só então a Happy agenda a entrevista com o gerente da loja. A IA apoia o processo, mas nunca aprova nem reprova ninguém.

## Status

- [x] Fase 0: estrutura inicial e página no ar
- [x] Fase 1: Happy conversando (chat + Gemini)
- [ ] Fase 2: ferramentas e planilha
- [ ] Fase 3: painel do recrutador e agendamento
- [ ] Fase 4: testes e uso responsável da IA
- [ ] Fase 5: entrega

## Estrutura do repositório

```text
app.py                -> chat do candidato com a Happy
pages/                -> painel do recrutador (Fase 3)
happy/agente.py       -> monta as instruções e conversa com o Gemini
prompts/              -> system prompt da Happy
conhecimento/         -> FAQ oficial, dados da vaga e candidatos de teste
testes/               -> roteiro de testes, prints e logs
docs/                 -> diagramas e evidências
requirements.txt      -> dependências
```

## Tecnologias

- **Python + Streamlit:** telas do chat e do painel
- **Gemini 3.8 Flash (API do Google):** o modelo de linguagem da Happy
- **Google Sheets:** simula o Pandapé e a agenda do gerente (a partir da Fase 2)
- **Streamlit Community Cloud:** hospedagem com link público

## Como testar

Abra o link do app e entre com um dos códigos fictícios: **ANA-001**, **MAR-002** ou **PED-003**. A Happy envia a abertura oficial e conduz a pré-entrevista.

## Como rodar no seu computador

1. Instale o Python 3.12.
2. Instale as dependências: `pip install -r requirements.txt`
3. Crie o arquivo `.streamlit/secrets.toml` com a linha `GEMINI_API_KEY = "sua-chave"`. Esse arquivo **não** vai para o GitHub.
4. Rode: `streamlit run app.py`

## Limitações conhecidas

- As respostas ainda não são salvas: ao recarregar a página, a conversa recomeça (a planilha entra na Fase 2).
- Os candidatos de teste ficam em `conhecimento/candidatos.json` até a ligação com a planilha.
- O resumo para o recrutador e o agendamento chegam nas Fases 2 e 3.
- O modelo principal é o `gemini-3.8-flash`. Se ele estiver sobrecarregado ou sem cota, a Happy tenta, nesta ordem, o `gemini-3.7-flash` e o `gemini-3.5-flash-lite`. Se todos falharem, ela espera 3 segundos e tenta de novo uma vez. Dá para trocar os modelos pelos secrets opcionais `GEMINI_MODEL` e `GEMINI_MODELOS_RESERVA` (separados por vírgula).
