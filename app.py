"""Contrata Happy: ponto de entrada do app.

Duas telas, no menu lateral:
- Chat do candidato (telas/chat.py): a conversa com a Happy;
- Painel do recrutador (telas/painel.py): resumos, alertas e a decisão humana.
"""

import streamlit as st

st.set_page_config(page_title="Contrata Happy", page_icon="💬")

pagina = st.navigation([
    st.Page("telas/chat.py", title="Chat do candidato", icon="💬", default=True),
    st.Page("telas/painel.py", title="Painel do recrutador", icon="📋"),
])
pagina.run()
