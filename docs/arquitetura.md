# Arquitetura do código: os módulos da Happy

O código é dividido em **quatro módulos**, cada um com uma responsabilidade só. A ideia é poder mexer em uma parte sem quebrar as outras, e os **testes automáticos** avisam se alguma coisa quebrou.

```mermaid
flowchart TD
    T["telas/<br/>chat e painel (Streamlit)"] --> P["happy/processo/<br/>regras do processo seletivo"]
    T --> I["happy/ia/<br/>Gemini e prompts"]
    T --> D["happy/dados/<br/>planilha (Google Sheets)"]
    P --> I
    P --> D
    I --> B["base: arquivos.py · datas.py · status.py"]
    D --> B
    P --> B
    I -.lê.-> PR["prompts/ e conhecimento/<br/>(arquivos de texto)"]
```

As setas mostram **quem pode usar quem**. A IA e os dados não se conhecem: quem junta os dois é o processo. Nada dentro de `happy/` usa o Streamlit, então tudo pode ser testado sem abrir o site. O teste `testes/test_arquitetura.py` confere essas regras sozinho.

## O que cada módulo faz

| Módulo | Responsabilidade | Arquivos |
|---|---|---|
| **Base** (`happy/`) | Coisas que todos usam | `arquivos.py` (lê prompts e conhecimento), `datas.py` (datas no fuso de SP), `status.py` (status do candidato e etapas) |
| **IA** (`happy/ia/`) | Tudo o que fala com o Gemini | `prompts.py` (monta o prompt RACE), `texto.py` (marca [FIM], comandos #, transcrição), `cliente.py` (classe Happy, modelos reserva, resumo) |
| **Dados** (`happy/dados/`) | Tudo o que lê e grava na planilha | `conexao.py`, `candidatos.py`, `agenda.py`, `resumos.py`, `conversas.py` e `planilha.py` (junta as partes) |
| **Processo** (`happy/processo/`) | As regras do processo seletivo | `conversa.py`, `ferramentas.py` (function calling), `pre_entrevista.py`, `decisoes.py`, `emails.py` |
| **Telas** (`telas/`) | O que aparece no site | `chat.py`, `painel.py`, `conexoes.py` (secrets), `textos.py` (nomes amigáveis) |

## Onde mexer para...

| Quero mudar... | Mexa em | Precisa de código? |
|---|---|---|
| O jeito de a Happy falar, as regras ou os guardrails | `prompts/system_prompt.md` | Não |
| O que a Happy faz numa etapa (ex.: as 7 perguntas) | `prompts/etapas/<etapa>.md` | Não |
| O resumo para o recrutador | `prompts/resumo_prompt.md` (e `happy/ia/prompts.py` se mudar os campos) | Às vezes |
| A FAQ, a vaga ou os candidatos de teste | `conhecimento/` | Não |
| O modelo do Gemini ou os modelos reserva | `happy/ia/cliente.py` (ou os secrets `GEMINI_MODEL`, `GEMINI_MODELOS_RESERVA`) | Não, pelos secrets |
| Regras da agenda (reservar, remarcar, horários que passaram) | `happy/dados/agenda.py` | Sim |
| Uma ferramenta nova para a IA | `happy/processo/ferramentas.py` **e** `FERRAMENTAS_POR_ETAPA` em `happy/ia/prompts.py` | Sim (há teste que confere as duas) |
| O que acontece quando o recrutador decide | `happy/processo/decisoes.py` | Sim |
| Os textos dos e-mails | `happy/processo/emails.py` | Sim, só texto |
| Um status ou uma etapa nova | `happy/status.py` + `prompts/etapas/` + `telas/textos.py` | Sim |
| Botões, títulos e aparência das telas | `telas/chat.py`, `telas/painel.py`, `telas/textos.py` | Sim |

## Como mexer sem quebrar

1. Faça a mudança no módulo certo (tabela acima).
2. Rode os testes: `python -m pytest` (ver [`testes/README.md`](../testes/README.md)).
3. Envie para o GitHub. A aba **Actions** roda os testes de novo e mostra ✅ ou ❌. O site no Streamlit atualiza sozinho.
4. Se criar uma regra nova, crie um teste para ela, para ninguém quebrar sem perceber.
