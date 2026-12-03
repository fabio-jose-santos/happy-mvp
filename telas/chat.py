"""Tela do chat do candidato com a Happy.

Esta tela só cuida do que aparece na página. As regras ficam em happy/processo:
- conversa.py: abrir, salvar e verificar novidades da conversa;
- ferramentas.py: o que a Happy pode fazer na agenda e nos pedidos ao recrutador;
- pre_entrevista.py: o que acontece quando a pré-entrevista termina.

O status do candidato na planilha decide a etapa (ver happy/status.py). A conversa é
uma só por candidato, como no WhatsApp. Com o chat aberto, a cada poucos segundos a
tela confere se há novidade (decisão do recrutador ou mensagem da recrutadora).
"""

import streamlit as st

from happy.arquivos import buscar_candidato_de_teste
from happy.dados import PlanilhaForaDoAr
from happy.ia import MENSAGEM_INSTABILIDADE, HappyForaDoAr
from happy.ia.prompts import montar_instrucoes
from happy.ia.texto import limpar_mensagem_do_candidato, separar_marca_fim
from happy.processo.conversa import (
    abrir_conversa, extras_da_etapa, nova_mensagem, salvar, verificar_novidades,
)
from happy.processo.ferramentas import EstadoDasFerramentas, criar_ferramentas
from happy.processo.pre_entrevista import concluir_pre_entrevista
from telas.conexoes import criar_happy, obter_planilha
from telas.textos import AVISO_ATENDIMENTO_HUMANO, NOME_DA_ETAPA

SEGUNDOS_ENTRE_VERIFICACOES = 15
AVATAR = {"model": "💬", "user": "🙂", "recrutador": "🧑‍💼"}
AVISO_RESUMO_PENDENTE = (
    "Suas respostas estão guardadas nesta conversa. Tivemos uma instabilidade para enviá-las ao "
    "recrutador e vamos tentar de novo sozinhos em instantes. Pode deixar esta página aberta."
)
CHAVES_DA_CONVERSA = (
    "candidato", "historico", "etapa", "extras", "atendimento", "ferramentas", "resumo", "resumo_salvo",
    "erro_resumo", "resumo_para_painel", "conversa_terminou", "ultimo_erro",
)


# ---------------------------------------------------------------- apoio
def recomecar():
    for chave in CHAVES_DA_CONVERSA:
        st.session_state.pop(chave, None)


def registrar_erro(erro: Exception, onde: str):
    st.session_state.ultimo_erro = f"{onde} -> {type(erro).__name__}: {erro}"
    print(f"[Happy] {st.session_state.ultimo_erro}", flush=True)  # aparece nos logs do Streamlit


def mostrar_erro_tecnico():
    """Mostra o motivo técnico da falha (útil para a equipe; o candidato pode ignorar)."""
    erro = st.session_state.get("ultimo_erro")
    if erro:
        with st.expander("Detalhes técnicos (para a equipe)"):
            st.code(erro[:1500])


def mostrar_mensagem(mensagem: dict):
    if mensagem.get("autor") == "recrutador":
        with st.chat_message("assistant", avatar=AVATAR["recrutador"]):
            st.caption("Pessoa da equipe de Recrutamento & Seleção")
            st.markdown(mensagem["texto"])
        return
    with st.chat_message("assistant" if mensagem["role"] == "model" else "user", avatar=AVATAR[mensagem["role"]]):
        st.markdown(mensagem["texto"])
        if mensagem.get("proativa"):
            st.caption(f"Mensagem enviada pela Happy em {mensagem.get('quando', '')}, após a decisão do recrutador")


# ---------------------------------------------------------------- conversa
def carregar_conversa(candidato: dict, planilha):
    """Abre a conversa do candidato (histórico, etapa e quem está atendendo) e guarda na sessão."""
    conversa = abrir_conversa(planilha, candidato, ao_falhar=registrar_erro)
    st.session_state.candidato = candidato
    st.session_state.etapa = conversa["etapa"]
    st.session_state.extras = conversa["extras"]
    st.session_state.historico = conversa["historico"]
    st.session_state.atendimento = conversa["atendimento"]
    st.session_state.setdefault("ferramentas", EstadoDasFerramentas())
    st.session_state.conversa_terminou = False


def registrar_conversa(planilha):
    """Grava a conversa na aba Conversas, juntando com mensagens que chegaram pelo painel."""
    if not planilha:
        return
    try:
        _, completa = salvar(planilha, st.session_state.candidato, st.session_state.etapa, st.session_state.historico)
        st.session_state.historico = completa
    except Exception as erro:  # o registro nunca atrapalha a conversa
        registrar_erro(erro, "Planilha (registro da conversa)")


def falar_com_happy(happy, planilha) -> bool:
    """Pede a próxima resposta da Happy. Devolve False se ela não respondeu."""
    candidato, etapa = st.session_state.candidato, st.session_state.etapa
    estado = st.session_state.setdefault("ferramentas", EstadoDasFerramentas())
    instrucoes = montar_instrucoes(candidato, etapa, st.session_state.get("extras"))
    ferramentas = criar_ferramentas(planilha, candidato["codigo"], etapa, estado, ao_falhar=registrar_erro)
    try:
        texto = happy.responder(instrucoes, st.session_state.historico, ferramentas)
    except Exception as erro:  # qualquer falha vira mensagem amigável, nunca tela de erro
        registrar_erro(erro, "Gemini")
        return False
    texto, terminou = separar_marca_fim(texto)
    st.session_state.historico.append(nova_mensagem("model", texto))
    st.session_state.ultimo_modelo = happy.ultimo_modelo
    if terminou and etapa == "pre_entrevista":
        st.session_state.conversa_terminou = True
    if estado.mudou_para_agendado:
        # Entrevista reservada ou remarcada: dali em diante a Happy conhece a data nova e pode remarcar.
        estado.mudou_para_agendado = False
        st.session_state.etapa = "agendado"
        try:
            st.session_state.extras = extras_da_etapa(planilha, candidato, "agendado")
        except Exception as erro:
            registrar_erro(erro, "Planilha (dados da entrevista)")
    registrar_conversa(planilha)
    return True


def finalizar_pre_entrevista(happy, planilha):
    """Gera o resumo e grava na planilha (uma vez por conversa; se falhar, dá para tentar de novo)."""
    candidato = st.session_state.candidato
    try:
        if not st.session_state.get("resumo"):  # guardado para não gerar de novo numa nova tentativa
            st.session_state.resumo = happy.gerar_resumo(st.session_state.historico, candidato["nome"])
        st.session_state.resumo_para_painel = concluir_pre_entrevista(
            planilha, candidato["codigo"], st.session_state.resumo)
        if planilha:
            # A conversa segue na etapa "aguardando": a Happy tira dúvidas e o chat espera a decisão.
            st.session_state.etapa = "aguardando"
            registrar_conversa(planilha)
        st.session_state.resumo_salvo = True
        st.session_state.pop("erro_resumo", None)
    except Exception as erro:
        registrar_erro(erro, "Resumo/planilha")
        st.session_state.erro_resumo = True


@st.fragment(run_every=SEGUNDOS_ENTRE_VERIFICACOES)
def esperar_novidades(happy, planilha):
    """Com o chat aberto, confere de tempos em tempos se há novidade.

    - Se o resumo da pré-entrevista não foi salvo (planilha ou Gemini fora do ar), tenta de novo.
    - Senão, confere se houve decisão do recrutador ou mensagem da recrutadora.
    """
    if not st.session_state.get("candidato"):
        return
    if st.session_state.get("erro_resumo"):
        st.session_state.pop("erro_resumo")
        finalizar_pre_entrevista(happy, planilha)
        if st.session_state.get("resumo_salvo"):
            st.rerun(scope="app")
        return
    try:
        atual = verificar_novidades(
            planilha, st.session_state.candidato["codigo"], st.session_state.get("etapa"),
            st.session_state.get("atendimento"), st.session_state.get("historico", []),
        )
    except Exception:
        return  # tenta de novo na próxima verificação
    if atual:
        st.session_state.novidade = atual
        st.rerun(scope="app")


# ---------------------------------------------------------------- tela
st.title("💬 Happy")
st.caption("Assistente virtual de Recrutamento & Seleção do Grupo Ri Happy")

with st.sidebar:
    st.info("Protótipo acadêmico (FIAP + Ri Happy). Todos os dados são fictícios.")
    st.caption("A Happy é uma inteligência artificial. Quem decide cada etapa é uma pessoa da equipe.")
    if st.session_state.get("candidato"):
        st.button("Sair da conversa", on_click=recomecar, use_container_width=True)

happy = criar_happy()
if not happy:
    st.error("A chave do Gemini não foi configurada nos secrets do Streamlit.")
    st.stop()
planilha, situacao_planilha = obter_planilha()

# Modo de teste (menu lateral): simula falhas só nesta aba, sem mexer na chave nem na planilha reais.
if st.session_state.get("simular_gemini"):
    happy = HappyForaDoAr()
if st.session_state.get("simular_planilha") and planilha:
    planilha, situacao_planilha = PlanilhaForaDoAr(), ("🧪", "fora do ar (simulação de teste)", None)

# Houve novidade enquanto o chat estava aberto: recarrega a conversa da planilha.
if st.session_state.get("novidade"):
    carregar_conversa(st.session_state.pop("novidade"), planilha)
    st.toast("Nova mensagem na sua conversa! 💬")

if not st.session_state.get("candidato"):
    # ------------------------------------------------------------ identificação
    st.write("Para começar, digite o código que você recebeu por e-mail.")
    with st.form("entrar"):
        codigo = st.text_input("Código do candidato", placeholder="Ex.: ANA-001")
        entrar = st.form_submit_button("Entrar na conversa")
    st.caption("Para testar, use um destes códigos fictícios: ANA-001, MAR-002 ou PED-003.")
    if entrar:
        candidato = None
        if planilha:
            try:
                candidato = planilha.buscar_candidato(codigo)
            except Exception as erro:
                registrar_erro(erro, "Planilha (buscar candidato)")
        if candidato is None:
            candidato = buscar_candidato_de_teste(codigo)  # se a planilha não responder
        if candidato:
            recomecar()
            carregar_conversa(candidato, planilha)
            st.rerun()
        else:
            st.warning("Código não encontrado. Confira e tente de novo.")
else:
    # ------------------------------------------------------------ conversa
    humano = st.session_state.get("atendimento") == "humano"

    # A Happy precisa falar primeiro (abertura da etapa ou mensagem nova).
    ultima = st.session_state.historico[-1] if st.session_state.historico else None
    if not humano and ultima and ultima["role"] == "user" and ultima.get("oculta"):
        with st.spinner("A Happy está digitando..."):
            if not falar_com_happy(happy, planilha):
                st.warning(MENSAGEM_INSTABILIDADE)
                mostrar_erro_tecnico()
                if st.button("Tentar de novo"):
                    st.rerun()
                st.stop()

    for mensagem in st.session_state.historico:
        if not mensagem.get("oculta"):
            mostrar_mensagem(mensagem)

    if humano:
        st.info(AVISO_ATENDIMENTO_HUMANO)

    pergunta = st.chat_input("Escreva sua mensagem")
    if pergunta:
        texto = limpar_mensagem_do_candidato(pergunta)
        if texto:
            st.session_state.historico.append(nova_mensagem("user", texto))
            with st.chat_message("user", avatar=AVATAR["user"]):
                st.markdown(texto)
            if humano:
                # A Happy está em pausa: a mensagem fica salva para a recrutadora responder pelo painel.
                registrar_conversa(planilha)
                st.caption("✓ Mensagem enviada para a equipe.")
            else:
                with st.chat_message("assistant", avatar=AVATAR["model"]):
                    with st.spinner("A Happy está digitando..."):
                        ok = falar_com_happy(happy, planilha)
                    if ok:
                        st.markdown(st.session_state.historico[-1]["texto"])
                    else:
                        st.session_state.historico.pop()  # devolve a mensagem para o candidato reenviar
                        st.warning(MENSAGEM_INSTABILIDADE)
                        mostrar_erro_tecnico()

    # Fim da pré-entrevista: resumo para o recrutador.
    if (st.session_state.get("conversa_terminou") and not st.session_state.get("resumo_salvo")
            and not st.session_state.get("erro_resumo")):
        with st.spinner("Enviando suas respostas para o recrutador..."):
            finalizar_pre_entrevista(happy, planilha)
    if st.session_state.get("erro_resumo"):
        st.info(AVISO_RESUMO_PENDENTE)
    if st.session_state.get("resumo_salvo") and st.session_state.get("etapa") == "aguardando":
        st.caption("✓ Suas respostas foram enviadas ao recrutador. Pode deixar esta conversa aberta: "
                   "se houver novidade, ela aparece aqui.")
    reserva = st.session_state.ferramentas.reserva if st.session_state.get("ferramentas") else None
    if reserva:
        st.caption(f"✓ Entrevista registrada na agenda: {reserva.get('dia_da_semana', '')}, "
                   f"{reserva['data']} às {reserva['horario']}.")

    if planilha:
        esperar_novidades(happy, planilha)

# ---------------------------------------------------------------- menu lateral (equipe)
with st.sidebar:
    st.divider()
    st.caption("Área da equipe")
    icone, texto_situacao, detalhe = situacao_planilha
    st.caption(f"Planilha: {icone} {texto_situacao}")
    if detalhe:
        with st.expander("Por que a planilha não conectou?"):
            st.code(detalhe[:1500])
    if st.session_state.get("etapa"):
        st.caption(f"Etapa desta conversa: {NOME_DA_ETAPA.get(st.session_state.etapa, st.session_state.etapa)}")
    if st.session_state.get("atendimento") == "humano":
        st.caption("Atendimento: pessoa da equipe (Happy em pausa)")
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
    with st.expander("🧪 Modo de teste (testes 12 e 13)"):
        st.caption("Simula uma falha só nesta aba do navegador. O site continua normal para todo mundo.")
        st.checkbox("Simular Gemini fora do ar", key="simular_gemini")
        st.checkbox("Simular planilha fora do ar", key="simular_planilha")
    if st.session_state.get("simular_gemini") or st.session_state.get("simular_planilha"):
        st.warning("🧪 Simulação de falha ligada")
