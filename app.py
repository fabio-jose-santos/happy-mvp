"""Chat do candidato com a Happy (Fases 1 e 2).

O candidato entra com o código recebido (ex.: ANA-001) e conversa com a Happy,
que faz a pré-entrevista e tira dúvidas com a FAQ oficial. Quando a conversa
termina, a Happy gera um resumo e grava na planilha (Resumos e Alertas), para o
recrutador decidir.
"""

import json

import streamlit as st

from happy.agente import (
    MENSAGEM_INSTABILIDADE,
    MODELO_PADRAO,
    MODELOS_RESERVA,
    Happy,
    buscar_candidato,
    limpar_mensagem_do_candidato,
    montar_instrucoes,
    separar_marca_fim,
)
from happy.planilha import Planilha

st.set_page_config(page_title="Happy | Contrata Happy", page_icon="💬")

AVATAR = {"model": "💬", "user": "🙂"}


def ler_segredo(nome: str, padrao=None):
    try:
        return st.secrets.get(nome, padrao)
    except Exception:
        return padrao


@st.cache_resource(show_spinner=False)
def conectar_planilha(credenciais_json: str, planilha_id: str) -> Planilha:
    return Planilha(json.loads(credenciais_json), planilha_id)


def obter_planilha():
    """Devolve (planilha ou None, situação para o menu lateral)."""
    planilha_id = ler_segredo("PLANILHA_ID")
    credenciais = ler_segredo("GCP_SERVICE_ACCOUNT_JSON")
    if not planilha_id or not credenciais:
        return None, ("⚪", "não configurada (usando dados de teste do código)", None)
    try:
        return conectar_planilha(credenciais.strip(), planilha_id.strip()), ("✅", "conectada", None)
    except Exception as erro:
        return None, ("❌", "não conectou", f"{type(erro).__name__}: {erro}")


def recomecar():
    for chave in ("candidato", "historico", "resumo", "resumo_salvo", "erro_resumo"):
        st.session_state.pop(chave, None)


def registrar_erro(erro: Exception, onde: str):
    st.session_state.ultimo_erro = f"{onde} -> {type(erro).__name__}: {erro}"
    print(f"[Happy] {st.session_state.ultimo_erro}", flush=True)  # aparece nos logs do Streamlit


def falar_com_happy(happy: Happy) -> bool:
    """Pede a próxima resposta da Happy. Devolve False se ela não respondeu."""
    instrucoes = montar_instrucoes(st.session_state.candidato)
    try:
        texto = happy.responder(instrucoes, st.session_state.historico)
    except Exception as erro:  # qualquer falha vira mensagem amigável, nunca tela de erro
        registrar_erro(erro, "Gemini")
        return False
    texto, terminou = separar_marca_fim(texto)
    st.session_state.historico.append({"role": "model", "texto": texto})
    st.session_state.ultimo_modelo = happy.ultimo_modelo
    if terminou:
        st.session_state.conversa_terminou = True
    return True


def finalizar_pre_entrevista(happy: Happy, planilha):
    """Gera o resumo da conversa e grava na planilha (uma vez por conversa)."""
    candidato = st.session_state.candidato
    try:
        if not st.session_state.get("resumo"):
            st.session_state.resumo = happy.gerar_resumo(st.session_state.historico, candidato["nome"])
        resumo = dict(st.session_state.resumo)
        alertas = list(resumo.pop("alertas", []) or [])
        # Garantia extra: requisito não atendido sempre vira alerta, mesmo se o modelo esquecer.
        for campo, nome in (("escala_6x1", "escala 6x1"), ("ensino_medio", "ensino médio completo")):
            if str(resumo.get(campo, "")).lower() == "não atendido" and not any(
                a.get("tipo") == "requisito_nao_atendido" and nome.split()[0] in a.get("descricao", "").lower()
                for a in alertas
            ):
                alertas.append({"tipo": "requisito_nao_atendido", "descricao": f"Candidato não atende: {nome}"})
        resumo["alertas"] = "; ".join(f"{a['tipo']}: {a['descricao']}" for a in alertas) or "nenhum"
        st.session_state.resumo_para_painel = {**resumo, "lista_alertas": alertas}

        if planilha:
            planilha.salvar_resumo(candidato["codigo"], resumo)
            for alerta in alertas:
                planilha.registrar_alerta(candidato["codigo"], alerta["tipo"], alerta["descricao"])
            encaminhado = any(a["tipo"] in ("pedido_de_pessoa", "caso_sensivel") for a in alertas)
            planilha.atualizar_status_candidato(
                candidato["codigo"],
                "encaminhado ao recrutador" if encaminhado else "aguardando decisao do recrutador",
            )
        st.session_state.resumo_salvo = True
        st.session_state.pop("erro_resumo", None)
    except Exception as erro:
        registrar_erro(erro, "Resumo/planilha")
        st.session_state.erro_resumo = True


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
planilha, situacao_planilha = obter_planilha()

# ---------------------------------------------------------------- identificação
if not st.session_state.get("candidato"):
    st.write("Para começar, digite o código que você recebeu por e-mail.")
    with st.form("entrar"):
        codigo = st.text_input("Código do candidato", placeholder="Ex.: ANA-001")
        entrar = st.form_submit_button("Começar conversa")
    st.caption("Para testar, use um destes códigos fictícios: ANA-001, MAR-002 ou PED-003.")
    if entrar:
        candidato = None
        if planilha:
            try:
                candidato = planilha.buscar_candidato(codigo)
            except Exception as erro:
                registrar_erro(erro, "Planilha (buscar candidato)")
        if candidato is None:
            candidato = buscar_candidato(codigo)  # dados de teste do código, se a planilha não responder
        if candidato:
            st.session_state.candidato = candidato
            st.session_state.conversa_terminou = False
            # Mensagem do sistema (não aparece na tela) que pede a abertura oficial.
            st.session_state.historico = [{"role": "user", "texto": "#INICIAR", "oculta": True}]
            if planilha:
                try:
                    planilha.atualizar_status_candidato(candidato["codigo"], "em pre-entrevista")
                except Exception as erro:
                    registrar_erro(erro, "Planilha (status)")
            st.rerun()
        else:
            st.warning("Código não encontrado. Confira e tente de novo.")
else:
    # ------------------------------------------------------------ conversa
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

    # Fim da pré-entrevista: resumo para o recrutador.
    if st.session_state.get("conversa_terminou") and not st.session_state.get("resumo_salvo") and not st.session_state.get("erro_resumo"):
        with st.spinner("Enviando suas respostas para o recrutador..."):
            finalizar_pre_entrevista(happy, planilha)
    if st.session_state.get("resumo_salvo"):
        st.caption("✓ Suas respostas foram enviadas ao recrutador.")

# ---------------------------------------------------------------- menu lateral (equipe)
with st.sidebar:
    st.divider()
    st.caption("Área da equipe")
    icone, texto_situacao, detalhe = situacao_planilha
    st.caption(f"Planilha: {icone} {texto_situacao}")
    if detalhe:
        with st.expander("Por que a planilha não conectou?"):
            st.code(detalhe[:1500])
    if st.session_state.get("ultimo_modelo"):
        st.caption(f"Última resposta gerada pelo modelo: `{st.session_state.ultimo_modelo}`")
    if st.session_state.get("erro_resumo"):
        st.warning("Não foi possível salvar o resumo. A conversa não foi perdida.")
        mostrar_erro_tecnico()
        if st.button("Tentar salvar de novo", use_container_width=True):
            st.session_state.pop("erro_resumo", None)
            st.rerun()
    if st.session_state.get("resumo_para_painel"):
        with st.expander("Prévia do resumo para o recrutador"):
            st.json(st.session_state.resumo_para_painel)
