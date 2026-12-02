# Contrata Happy: MVP da Happy

Assistente virtual de pré-entrevista do Grupo Ri Happy, desenvolvida pelo grupo **Happy Hire** (turma 1TAGOR) no Enterprise Challenge FIAP + Ri Happy.

> Protótipo acadêmico. Todos os dados usados são fictícios.

## Objetivo

Depois que o recrutador aprova um currículo, a Happy faz a pré-entrevista pelo chat, tira dúvidas com a FAQ oficial e gera um resumo. O recrutador decide quem segue, e só então a Happy agenda a entrevista com o gerente da loja. A IA apoia o processo, mas nunca aprova nem reprova ninguém.

## Status

- [x] Fase 0: estrutura inicial e página no ar
- [ ] Fase 1: Happy conversando (chat + Gemini)
- [ ] Fase 2: ferramentas e planilha
- [ ] Fase 3: painel do recrutador e agendamento
- [ ] Fase 4: testes e uso responsável da IA
- [ ] Fase 5: entrega

## Estrutura do repositório

```text
app.py                -> página do candidato (chat a partir da Fase 1)
pages/                -> painel do recrutador (Fase 3)
happy/                -> lógica do agente e acesso à planilha
prompts/              -> system prompt da Happy
conhecimento/         -> FAQ oficial e dados da vaga
testes/               -> roteiro de testes, prints e logs
docs/                 -> diagramas e evidências
requirements.txt      -> dependências
```

## Tecnologias

- **Python + Streamlit:** telas do chat e do painel
- **Gemini 3.8 Flash (API do Google):** o modelo de linguagem da Happy
- **Google Sheets:** simula o Pandapé e a agenda do gerente (a partir da Fase 2)
- **Streamlit Community Cloud:** hospedagem com link público

## Como rodar no seu computador

1. Instale o Python 3.12.
2. Instale as dependências: `pip install -r requirements.txt`
3. Crie o arquivo `.streamlit/secrets.toml` com a linha `GEMINI_API_KEY = "sua-chave"`. Esse arquivo **não** vai para o GitHub.
4. Rode: `streamlit run app.py`

## Limitações conhecidas

- Fase 0: a página ainda não conversa; ela só confirma que o site está no ar e que a chave foi configurada.
