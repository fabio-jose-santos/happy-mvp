# Contrata Happy: MVP da Happy

Assistente virtual de pré-entrevista do Grupo Ri Happy, desenvolvida pelo grupo **Happy Hire** (turma 1TAGOR) no Enterprise Challenge FIAP + Ri Happy.

**Acesse o MVP:** https://contrata-happy.streamlit.app/

> Protótipo acadêmico. Todos os dados usados são fictícios.

## Objetivo

Depois que o recrutador aprova um currículo, a Happy faz a pré-entrevista pelo chat, tira dúvidas com a FAQ oficial e gera um resumo. O recrutador decide quem segue, e só então a Happy agenda a entrevista com o gerente da loja. A IA apoia o processo, mas nunca aprova nem reprova ninguém.

## Status

- [x] Fase 0: estrutura inicial e página no ar
- [x] Fase 1: Happy conversando (chat + Gemini)
- [x] Fase 2: resumo e alertas gravados na planilha (falta o registro completo da conversa)
- [ ] Fase 3: painel do recrutador e agendamento
- [ ] Fase 4: testes e uso responsável da IA
- [ ] Fase 5: entrega

## Estrutura do repositório

```text
app.py                -> chat do candidato com a Happy
pages/                -> painel do recrutador (Fase 3)
happy/agente.py       -> monta as instruções, conversa com o Gemini e gera o resumo
happy/planilha.py     -> leitura e gravação no Google Sheets (Candidatos, Resumos, Alertas)
prompts/              -> system prompt da Happy e instruções do resumo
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

Abra o link do app (https://contrata-happy.streamlit.app/) e entre com um dos códigos fictícios: **ANA-001**, **MAR-002** ou **PED-003**. A Happy envia a abertura oficial e conduz a pré-entrevista.

## Como rodar no seu computador

1. Instale o Python 3.12.
2. Instale as dependências: `pip install -r requirements.txt`
3. Crie o arquivo `.streamlit/secrets.toml` (ele **não** vai para o GitHub) com:
   - `GEMINI_API_KEY = "sua-chave"`
   - opcional, para gravar na planilha: `PLANILHA_ID = "id-da-planilha"` e `GCP_SERVICE_ACCOUNT_JSON = '''conteúdo do arquivo .json da conta de serviço'''`
4. Rode: `streamlit run app.py`

## Limitações conhecidas

- Ao recarregar a página, a conversa recomeça. O que fica salvo é o resumo final, na planilha.
- Sem a planilha configurada, a Happy usa os candidatos de teste de `conhecimento/candidatos.json` e mostra o resumo só no menu lateral.
- O painel do recrutador e o agendamento chegam na Fase 3.
- O modelo principal é o `gemini-3.8-flash`. Se ele estiver sobrecarregado ou sem cota, a Happy tenta, nesta ordem, o `gemini-3.7-flash` e o `gemini-3.5-flash-lite`. Se todos falharem, ela espera 3 segundos e tenta de novo uma vez. Dá para trocar os modelos pelos secrets opcionais `GEMINI_MODEL` e `GEMINI_MODELOS_RESERVA` (separados por vírgula).
