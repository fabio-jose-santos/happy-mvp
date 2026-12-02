"""Happy: o "cérebro" do MVP Contrata Happy, separado em módulos.

    happy/arquivos.py  -> lê os arquivos de texto do projeto (prompts e conhecimento)
    happy/datas.py     -> datas e horários no fuso de São Paulo
    happy/status.py    -> nomes dos status e das etapas (a "língua comum" entre os módulos)
    happy/ia/          -> tudo o que fala com o Gemini (prompt, respostas, resumo)
    happy/dados/       -> tudo o que lê e grava na planilha do Google Sheets
    happy/processo/    -> as regras do processo seletivo (usa a IA e os dados)

Nada dentro de happy/ usa o Streamlit: as telas ficam em telas/. Assim dá para
testar tudo sem abrir o site (ver testes/).
"""
