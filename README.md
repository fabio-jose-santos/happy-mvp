# Contrata Happy: MVP da Happy

Assistente virtual de pré-entrevista do Grupo Ri Happy, desenvolvida pelo grupo **Happy Hire** (turma 1TAGOR) no Enterprise Challenge FIAP + Ri Happy.

**Acesse o MVP:** https://contrata-happy.streamlit.app/

> Protótipo acadêmico. Todos os dados usados são fictícios.

## Objetivo

Depois que o recrutador aprova um currículo, a Happy faz a pré-entrevista pelo chat, tira dúvidas com a FAQ oficial e gera um resumo. O recrutador decide quem segue, e só então a Happy agenda a entrevista com o gerente da loja. A IA apoia o processo, mas nunca aprova nem reprova ninguém.

## Status

- [x] Fase 0: estrutura inicial e página no ar
- [x] Fase 1: Happy conversando (chat + Gemini)
- [x] Fase 2: resumo, alertas e registro completo da conversa gravados na planilha
- [x] Fase 3: painel do recrutador e agendamento
- [ ] Fase 4: testes e uso responsável da IA
- [ ] Fase 5: entrega

## Estrutura do repositório

O código é dividido em módulos, cada um com uma responsabilidade. Cada pasta tem um README explicando o que tem dentro, e [`docs/arquitetura.md`](docs/arquitetura.md) mostra como os módulos se ligam e **onde mexer para mudar cada coisa**.

```text
app.py                 -> ponto de entrada: menu com as duas telas
telas/                 -> o que aparece no site (chat do candidato e painel do recrutador)
happy/                 -> o "cérebro" do MVP, sem nada de tela
  arquivos.py, datas.py, status.py  -> base usada por todos
  ia/                  -> tudo o que fala com o Gemini (prompt, respostas, resumo)
  dados/               -> tudo o que lê e grava na planilha (uma parte por aba)
  processo/            -> regras do processo seletivo (conversa, ferramentas, decisões, e-mails)
prompts/               -> instruções da Happy em texto (RACE + guardrails), uma ação por etapa
conhecimento/          -> FAQ oficial, dados da vaga e candidatos de teste
testes/                -> testes automáticos e roteiro de casos-limite
docs/                  -> arquitetura, explicação do prompt e evidências
requirements.txt       -> dependências do site
requirements-dev.txt   -> dependências para rodar os testes
```

## Tecnologias

- **Python + Streamlit:** telas do chat e do painel
- **Gemini 3.8 Flash (API do Google):** o modelo de linguagem da Happy
- **Google Sheets (gspread + conta de serviço):** simula o Pandapé e a agenda do gerente. Abas: Candidatos, Agenda, Resumos, Alertas e Conversas
- **Function calling do Gemini:** depois da pré-entrevista, a Happy usa ferramentas que o código executa: `listar_horarios_livres`, `reservar_horario` e `remarcar_horario` (aba Agenda) e `registrar_pedido_ao_recrutador` (aba Alertas)
- **Streamlit Community Cloud:** hospedagem com link público

## Como testar

Abra o link do app (https://contrata-happy.streamlit.app/). O fluxo completo:

1. **Chat do candidato:** entre com um código fictício (**ANA-001**, **MAR-002** ou **PED-003**) e faça a pré-entrevista. No fim, o resumo vai para a planilha.
2. **Painel do recrutador** (menu lateral): leia o resumo e os alertas e clique em **Convidar para entrevista** ou **Não seguir** (com o motivo).
3. **Chat do candidato:** a Happy já mandou a mensagem da decisão na mesma conversa, como faria no WhatsApp. Se o chat estiver aberto, ela aparece sozinha em até 15 segundos; se não, aparece ao entrar com o código. Se foi convidado, a Happy oferece os horários livres e reserva o escolhido; se não segue, ela dá o retorno com o motivo informado.
4. No painel, confira a entrevista agendada, o e-mail simulado e a conversa registrada. O botão **Reiniciar demonstração** volta tudo ao início.

No painel, o recrutador também pode adicionar e remover horários da agenda, marcar alertas como resolvidos, desfazer uma decisão e cancelar um agendamento.

**Atendimento humano:** na conversa de cada candidato, a recrutadora pode **assumir** o atendimento e **escrever** direto ao candidato. A Happy fica em pausa até ela clicar em **Devolver a conversa para a Happy**. Depois de agendada, a entrevista pode ser **remarcada pela própria Happy**, com um aviso informativo no painel.

**Modo de teste:** no menu lateral do chat, a seção **🧪 Modo de teste** simula o Gemini ou a planilha fora do ar só naquela aba do navegador (testes 12 e 13), sem afetar o site para os outros.

Os casos fora do "caminho feliz" (respostas vagas, horário disputado, falhas do serviço etc.) estão em [`testes/casos_limite.md`](testes/casos_limite.md).

A etapa de cada candidato vem do status dele na aba Candidatos:

| Status na planilha | O que a Happy faz |
|---|---|
| aguardando pre-entrevista / em pre-entrevista | Pré-entrevista com as 7 perguntas |
| aguardando decisao do recrutador / encaminhado ao recrutador | Tira dúvidas e explica que o recrutador está analisando; não agenda |
| convidado para entrevista | Oferece os horários livres e reserva o escolhido |
| entrevista agendada | Lembra data e horário e tira dúvidas |
| nao seguira no processo | Dá o retorno respeitoso, só com o motivo do recrutador |

## Como rodar no seu computador

1. Instale o Python 3.12.
2. Instale as dependências: `pip install -r requirements.txt`
3. Crie o arquivo `.streamlit/secrets.toml` (ele **não** vai para o GitHub) com:
   - `GEMINI_API_KEY = "sua-chave"`
   - opcional, para gravar na planilha: `PLANILHA_ID = "id-da-planilha"` e `GCP_SERVICE_ACCOUNT_JSON = '''conteúdo do arquivo .json da conta de serviço'''`
4. Rode: `streamlit run app.py`

## Testes automáticos

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Usam uma planilha e uma Happy de mentira, então rodam sem internet. No GitHub, rodam sozinhos a cada mudança (aba **Actions**). Detalhes em [`testes/README.md`](testes/README.md).

## Limitações conhecidas

- Não há login: quem souber o código de um candidato entra na conversa dele.
- A conversa é uma só por candidato e fica salva na aba Conversas; ao voltar com o código, o candidato vê o histórico e a Happy continua de onde parou.
- O aviso da decisão aparece no próprio chat (no WhatsApp real, seria uma mensagem de modelo aprovado pela Meta) e o e-mail é simulado.
- Sem a planilha configurada, a Happy usa os candidatos de teste de `conhecimento/candidatos.json`, só faz a pré-entrevista e o painel não abre.
- O painel do recrutador não tem login: no MVP ele fica aberto para os avaliadores.
- Os e-mails ao candidato são simulados: o texto aparece no painel, mas nada é enviado.
- Antes de reservar, o código lê a agenda de novo e confere a gravação, mas uma planilha não é um banco de dados: dois cliques no mesmo segundo ainda podem disputar um horário.
- Há uma vaga de exemplo e um gerente; no sistema real, viriam do Pandapé e do Google Agenda.
- O modelo principal é o `gemini-3.8-flash`. Se ele estiver sobrecarregado ou sem cota, a Happy tenta, nesta ordem, o `gemini-3.7-flash` e o `gemini-3.5-flash-lite`. Se todos falharem, ela espera 3 segundos e tenta de novo uma vez. Dá para trocar os modelos pelos secrets opcionais `GEMINI_MODEL` e `GEMINI_MODELOS_RESERVA` (separados por vírgula).
