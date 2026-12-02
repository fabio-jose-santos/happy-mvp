# Módulo Processo (`happy/processo/`)

As **regras do processo seletivo**. Junta a IA (`happy/ia`) e os dados (`happy/dados`). Não usa o Streamlit: as telas chamam estas funções.

| Arquivo | O que faz |
|---|---|
| `conversa.py` | A conversa contínua por candidato: abrir, salvar sem perder mensagens, verificar novidades, mensagem da Happy após a decisão e atendimento humano |
| `ferramentas.py` | As funções que a Happy pode chamar (function calling): agenda e pedidos ao recrutador, por etapa |
| `pre_entrevista.py` | O fim da pré-entrevista: organiza o resumo, garante o alerta de requisito não atendido, grava e muda o status |
| `decisoes.py` | As ações do painel: convidar, não seguir (exige motivo), desfazer decisão e cancelar agendamento |
| `emails.py` | Os textos dos e-mails simulados |
