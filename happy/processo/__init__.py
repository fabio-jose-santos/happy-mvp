"""Módulo Processo: as regras do processo seletivo.

Junta a IA (happy/ia) e os dados (happy/dados) para fazer cada passo acontecer:

    conversa.py        -> a conversa contínua por candidato (abrir, salvar, novidades, atendimento humano)
    ferramentas.py     -> as funções que a Happy pode chamar (agenda e pedidos ao recrutador)
    pre_entrevista.py  -> o que acontece quando a pré-entrevista termina (resumo, alertas, status)
    decisoes.py        -> as ações do recrutador no painel (convidar, não seguir, desfazer, cancelar)
    emails.py          -> os textos dos e-mails simulados

Regra: este módulo não usa o Streamlit; as telas (pasta telas/) chamam estas funções.
"""
