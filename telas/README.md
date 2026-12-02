# Telas (`telas/`)

O que aparece no site (Streamlit). As telas **só desenham a página** e chamam o módulo `happy/processo`.

| Arquivo | O que faz |
|---|---|
| `chat.py` | Chat do candidato com a Happy |
| `painel.py` | Painel do recrutador: resumos, alertas, decisão, agenda e atendimento humano |
| `conexoes.py` | Lê os secrets do Streamlit e cria a Happy e a planilha |
| `textos.py` | Nomes amigáveis de status, etapas, alertas e campos do resumo |

O menu com as duas telas fica em `app.py`, na pasta principal.
