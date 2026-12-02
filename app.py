"""Chat do candidato com a Happy (Fase 1).

O candidato entra com o código recebido (ex.: ANA-001) e conversa com a Happy,
que faz a pré-entrevista e tira dúvidas com a FAQ oficial.
"""

import streamlit as st

from happy.agente import (
    MENSAGEM_INSTABILIDADE,
    MODELO_PADRAO,
    MODELOS_RESERVA,
    Happy,
    buscar_candidato,
    limpar_mensagem_do_candidato,
    montar_instrucoes,
)

st.set_page_config(page_title="Happy | Contrata Happy", page_icon="💬")

AVATAR = {"model": "💬", "user": "🙂"}


def ler_segredo(nome: str, padrao=None):
    try:
        return st.secrets.get(nome, padrao)
    except Exception:
        return padrao


def recomecar():
    for chave in ("candidato", "historico"):
        st.session_state.pop(chave, None)


def falar_com_happy(happy: Happy) -> bool:
    """Pede a próxima resposta da Happy. Devolve False se ela não respondeu."""
    instrucoes = montar_instrucoes(st.session_state.candidato)
    try:
        texto = happy.responder(instrucoes, st.session_state.historico)
    except Exception as erro:  # qualquer falha vira mensagem amigável, nunca tela de erro
        st.session_state.ultimo_erro = f"{type(erro).__name__}: {erro}"
        print(f"[Happy] Falha ao chamar o Gemini: {erro}", flush=True)  # aparece nos logs do Streamlit
        return False
    st.session_state.historico.append({"role": "model", "texto": texto})
    st.session_state.ultimo_modelo = happy.ultimo_modelo
    return True


def mostrar_erro_tecnico():
    """Mostra o motivo técnico da falha (útil para a equipe; o candidato pode ignorar)."""
    erro = st.session_state.get("ultimo_erro")
    if erro:
        with st.expander("Detalhes técnicos (para a equipe)"):
            st.code(erro[:1500])


# ---------------------------------------------------------------- topo
st.title("💬 Happy")
st.caption("Assistente virtual de Recrutamento & Seleção do Grupo Ri Happy")

with st.sidebar:
    st.info("Protótipo acadêmico (FIAP + Ri Happy). Todos os dados são fictícios.")
    st.caption("A Happy é uma inteligência artificial. Quem decide cada etapa é uma pessoa da equipe.")
    if st.session_state.get("candidato"):
        st.button("Recomeçar conversa", on_click=recomecar, use_container_width=True)

api_key = ler_segredo("GEMINI_API_KEY")
if not api_key:
    st.error("A chave do Gemini não foi configurada nos secrets do Streamlit.")
    st.stop()

happy = Happy(
    api_key=api_key,
    modelo=ler_segredo("GEMINI_MODEL", MODELO_PADRAO),
    modelos_reserva=[m.strip() for m in ler_segredo("GEMINI_MODELOS_RESERVA", ",".join(MODELOS_RESERVA)).split(",")],
)

# ---------------------------------------------------------------- identificação
if not st.session_state.get("candidato"):
    st.write("Para começar, digite o código que você recebeu por e-mail.")
    with st.form("entrar"):
        codigo = st.text_input("Código do candidato", placeholder="Ex.: ANA-001")
        entrar = st.form_submit_button("Começar conversa")
    st.caption("Para testar, use um destes códigos fictícios: ANA-001, MAR-002 ou PED-003.")
    if entrar:
        candidato = buscar_candidato(codigo)
        if candidato:
            st.session_state.candidato = candidato
            # Mensagem do sistema (não aparece na tela) que pede a abertura oficial.
            st.session_state.historico = [{"role": "user", "texto": "#INICIAR", "oculta": True}]
            st.rerun()
        else:
            st.warning("Código não encontrado. Confira e tente de novo.")
    st.stop()

# ---------------------------------------------------------------- conversa
historico = st.session_state.historico

# Primeira resposta: a abertura oficial da Happy.
if historico and historico[-1]["role"] == "user":
    with st.spinner("A Happy está digitando..."):
        if not falar_com_happy(happy):
            st.warning(MENSAGEM_INSTABILIDADE)
            mostrar_erro_tecnico()
            if st.button("Tentar de novo"):
                st.rerun()
            st.stop()

for mensagem in historico:
    if mensagem.get("oculta"):
        continue
    with st.chat_message("assistant" if mensagem["role"] == "model" else "user", avatar=AVATAR[mensagem["role"]]):
        st.markdown(mensagem["texto"])

pergunta = st.chat_input("Escreva sua mensagem")
if pergunta:
    texto = limpar_mensagem_do_candidato(pergunta)
    if texto:
        historico.append({"role": "user", "texto": texto})
        with st.chat_message("user", avatar=AVATAR["user"]):
            st.markdown(texto)
        with st.chat_message("assistant", avatar=AVATAR["model"]):
            with st.spinner("A Happy está digitando..."):
                ok = falar_com_happy(happy)
            if ok:
                st.markdown(historico[-1]["texto"])
            else:
                historico.pop()  # devolve a mensagem para o candidato reenviar
                st.warning(MENSAGEM_INSTABILIDADE)
                mostrar_erro_tecnico()

# ---------------------------------------------------------------- transparência
if st.session_state.get("ultimo_modelo"):
    with st.sidebar:
        st.caption(f"Última resposta gerada pelo modelo: `{st.session_state.ultimo_modelo}`")
