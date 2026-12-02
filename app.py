"""Página inicial da Happy (Fase 0).

Por enquanto, só confirma que o site está no ar e que a chave do Gemini
foi configurada nos secrets do Streamlit. O chat entra na Fase 1.
"""

import streamlit as st

st.set_page_config(page_title="Happy | Contrata Happy", page_icon="💬")

st.title("Olá, eu sou a Happy! 👋")
st.write("Assistente virtual de Recrutamento & Seleção do Grupo Ri Happy.")
st.info("Protótipo acadêmico (FIAP + Ri Happy). Todos os dados são fictícios.")

# Confere se a chave do Gemini existe nos secrets, sem nunca mostrar a chave.
try:
    chave_ok = "GEMINI_API_KEY" in st.secrets
except Exception:
    chave_ok = False

st.write("Chave da API configurada:", "✅ sim" if chave_ok else "❌ ainda não")
