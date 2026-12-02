"""Chat do candidato com a Happy.

O candidato entra com o código recebido (ex.: ANA-001). O status dele na planilha
decide a etapa da conversa (ver happy/fluxo.py):
- pré-entrevista: as 7 perguntas; no fim, o resumo vai para a planilha;
- aguardando: a Happy tira dúvidas e explica que o recrutador está analisando;
- agendamento: a Happy oferece os horários livres e reserva o escolhido;
- agendado: a Happy lembra a data, tira dúvidas e remarca, se preciso;
- retorno: a Happy avisa, com respeito, que o processo não vai seguir.

A conversa é uma só por candidato, como no WhatsApp: fica salva na aba Conversas e,
quando ele volta, continua de onde parou. Com o chat aberto, a cada poucos segundos o
app confere se há novidade (decisão do recrutador ou mensagem da recrutadora).
Se a recrutadora assumir a conversa pelo painel, a Happy fica em pausa.
"""

import streamlit as st

from happy import fluxo
from happy.agente import (
    MENSAGEM_INSTABILIDADE,
    buscar_candidato,
    limpar_mensagem_do_candidato,
    montar_instrucoes,
    separar_marca_fim,
)
from happy.conexoes import criar_happy, obter_planilha
from happy.conversa import extras_da_etapa, mensagem_iniciar, nova_mensagem, salvar

SEGUNDOS_ENTRE_VERIFICACOES = 15

AVATAR = {"model": "💬", "user": "🙂", "recrutador": "🧑‍💼"}
CHAVES_DA_CONVERSA = (
    "candidato", "historico", "etapa", "extras", "atendimento", "resumo", "resumo_salvo", "erro_resumo",
    "resumo_para_painel", "conversa_terminou", "reserva", "ultimo_erro", "pedidos_registrados", "virou_agendado",
)
NOME_DA_ETAPA = {
    "pre_entrevista": "pré-entrevista",
    "aguardando": "aguardando a decisão do recrutador",
    "agendamento": "agendamento da entrevista",
    "agendado": "entrevista agendada",
    "retorno": "retorno ao candidato",
}
AVISO_ATENDIMENTO_HUMANO = (
    "🧑‍💼 Uma pessoa da equipe de Recrutamento & Seleção está acompanhando sua conversa "
    "e vai responder por aqui."
)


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


# ---------------------------------------------------------------- ferramentas (function calling)
TIPOS_DE_PEDIDO = ("remarcar", "desistencia", "sem_horario", "contestacao", "pedido_de_pessoa",
                   "duvida_sem_resposta", "caso_sensivel", "dados_pessoais")
ERRO_DA_AGENDA = {"ok": False, "motivo": "a agenda está indisponível agora; peça para tentar em instantes"}


def ferramenta_de_pedidos(planilha, codigo: str):
    """Ferramenta das etapas depois da pré-entrevista: o que a Happy promete avisar vira alerta no painel."""

    def registrar_pedido_ao_recrutador(tipo: str, descricao: str) -> dict:
        """Registra um pedido do candidato para o recrutador ver no painel.

        Args:
            tipo: um destes: remarcar, desistencia, sem_horario, contestacao, pedido_de_pessoa,
                duvida_sem_resposta, caso_sensivel, dados_pessoais.
            descricao: uma frase curta com o pedido, sem dados sensíveis.
        """
        tipo = tipo if tipo in TIPOS_DE_PEDIDO else "pedido_de_pessoa"
        registrados = st.session_state.setdefault("pedidos_registrados", set())
        if (tipo, descricao) in registrados:
            return {"ok": True, "observacao": "este pedido já tinha sido registrado"}
        try:
            planilha.registrar_alerta(codigo, tipo, descricao)
        except Exception as erro:
            registrar_erro(erro, "Planilha (pedido ao recrutador)")
            return {"ok": False, "motivo": "não foi possível registrar agora; diga que o recrutador será avisado assim que possível"}
        registrados.add((tipo, descricao))
        return {"ok": True}

    return registrar_pedido_ao_recrutador


def ferramentas_de_agenda(planilha, codigo: str, etapa: str) -> list:
    """Funções de agenda que a Happy pode chamar (function calling).

    A IA decide quando chamar; quem lê e grava na planilha é o código, então a Happy
    nunca inventa horários nem reserva um horário ocupado.
    - agendamento: listar_horarios_livres e reservar_horario
    - agendado: listar_horarios_livres e remarcar_horario
    """

    def listar_horarios_livres() -> dict:
        """Lista os horários livres para a entrevista presencial com o gerente da loja."""
        try:
            horarios = [
                {"dia_da_semana": h.get("dia_da_semana", ""), "data": h.get("data", ""),
                 "horario": h.get("horario", ""), "loja": h.get("loja", "")}
                for h in planilha.horarios_livres()
            ]
        except Exception as erro:
            registrar_erro(erro, "Agenda (listar)")
            return ERRO_DA_AGENDA
        if not horarios:
            return {"ok": True, "horarios": [], "observacao": "não há horários livres na agenda"}
        return {"ok": True, "horarios": horarios}

    def reservar_horario(data: str, horario: str) -> dict:
        """Reserva um horário livre para a entrevista do candidato.

        Args:
            data: a data exatamente como veio de listar_horarios_livres (ex.: 01/03/2027).
            horario: o horário exatamente como veio de listar_horarios_livres (ex.: 10:00).
        """
        try:
            resultado = planilha.reservar_horario(codigo, data, horario)
        except Exception as erro:
            registrar_erro(erro, "Agenda (reservar)")
            return ERRO_DA_AGENDA
        if resultado.get("ok"):
            st.session_state.reserva = resultado
            st.session_state.virou_agendado = True  # a partir da próxima mensagem, etapa "agendado"
        return resultado

    def remarcar_horario(data: str, horario: str) -> dict:
        """Troca a entrevista já agendada para outro horário livre (o horário antigo é liberado).

        Args:
            data: a data nova exatamente como veio de listar_horarios_livres (ex.: 02/03/2027).
            horario: o horário novo exatamente como veio de listar_horarios_livres (ex.: 15:00).
        """
        try:
            resultado = planilha.remarcar_horario(codigo, data, horario)
        except Exception as erro:
            registrar_erro(erro, "Agenda (remarcar)")
            return ERRO_DA_AGENDA
        if resultado.get("ok"):
            st.session_state.reserva = resultado
            st.session_state.virou_agendado = True  # atualiza os dados da entrevista para a Happy
            if resultado.get("anterior"):
                try:  # aviso informativo para o recrutador e o gerente
                    planilha.registrar_alerta(
                        codigo, "remarcou",
                        f"Remarcou de {resultado['anterior']} para {resultado['data']} às {resultado['horario']}",
                    )
                except Exception as erro:
                    registrar_erro(erro, "Planilha (aviso de remarcação)")
        return resultado

    if etapa == "agendado":
        return [listar_horarios_livres, remarcar_horario]
    return [listar_horarios_livres, reservar_horario]


# ---------------------------------------------------------------- conversa
def abrir_conversa(candidato: dict, planilha):
    """Carrega a conversa do candidato e decide se a Happy precisa mandar a mensagem da etapa."""
    etapa = fluxo.etapa_do_status(candidato.get("status", ""))
    extras, conversa = {}, None
    if planilha:
        try:
            if etapa == "pre_entrevista":
                planilha.atualizar_status_candidato(candidato["codigo"], fluxo.EM_PRE)
            extras = extras_da_etapa(planilha, candidato, etapa)
            conversa = planilha.carregar_conversa(candidato["codigo"])
        except Exception as erro:
            registrar_erro(erro, "Planilha (abrir conversa)")
    historico = list(conversa["historico"]) if conversa else []
    atendimento = conversa["atendimento"] if conversa else "happy"
    # Etapa nova (ou primeira conversa): a Happy manda a primeira mensagem, se ela estiver atendendo.
    if atendimento == "happy" and (not historico or conversa.get("etapa") != etapa):
        historico.append(mensagem_iniciar())
    st.session_state.candidato = candidato
    st.session_state.etapa = etapa
    st.session_state.extras = extras
    st.session_state.historico = historico
    st.session_state.atendimento = atendimento
    st.session_state.conversa_terminou = False


def falar_com_happy(happy, planilha) -> bool:
    """Pede a próxima resposta da Happy. Devolve False se ela não respondeu."""
    candidato = st.session_state.candidato
    etapa = st.session_state.etapa
    instrucoes = montar_instrucoes(candidato, etapa, st.session_state.get("extras"))
    ferramentas = None
    if planilha and etapa != "pre_entrevista":
        ferramentas = [ferramenta_de_pedidos(planilha, candidato["codigo"])]
        if etapa in ("agendamento", "agendado"):
            ferramentas += ferramentas_de_agenda(planilha, candidato["codigo"], etapa)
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
    if st.session_state.pop("virou_agendado", False) and planilha:
        # Entrevista reservada ou remarcada: dali em diante a Happy conhece a data nova e pode remarcar.
        st.session_state.etapa = "agendado"
        try:
            st.session_state.extras = extras_da_etapa(planilha, candidato, "agendado")
        except Exception as erro:
            registrar_erro(erro, "Planilha (dados da entrevista)")
    registrar_conversa(planilha)
    return True


def registrar_conversa(planilha):
    """Grava a conversa na aba Conversas, juntando com mensagens que chegaram pelo painel."""
    if not planilha:
        return
    try:
        _, completa = salvar(planilha, st.session_state.candidato, st.session_state.etapa, st.session_state.historico)
        st.session_state.historico = completa
    except Exception as erro:  # o registro nunca atrapalha a conversa
        registrar_erro(erro, "Planilha (registro da conversa)")


def finalizar_pre_entrevista(happy, planilha):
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
                candidato["codigo"], fluxo.ENCAMINHADO if encaminhado else fluxo.AGUARDANDO_DECISAO
            )
            # A conversa segue na etapa "aguardando": a Happy tira dúvidas e o chat espera a decisão.
            st.session_state.etapa = "aguardando"
            registrar_conversa(planilha)
        st.session_state.resumo_salvo = True
        st.session_state.pop("erro_resumo", None)
    except Exception as erro:
        registrar_erro(erro, "Resumo/planilha")
        st.session_state.erro_resumo = True


@st.fragment(run_every=SEGUNDOS_ENTRE_VERIFICACOES)
def verificar_novidades(planilha):
    """Com o chat aberto, confere de tempos em tempos se houve decisão ou mensagem da recrutadora."""
    candidato = st.session_state.get("candidato")
    if not candidato:
        return
    try:
        dados = planilha.ler_tudo(("Candidatos", "Conversas"))  # uma leitura só
    except Exception:
        return  # tenta de novo na próxima verificação
    codigo = candidato["codigo"].upper()
    atual = next((c for c in dados["Candidatos"] if c.get("codigo", "").upper() == codigo), None)
    if not atual:
        return
    conversa = planilha.carregar_conversa(codigo, dados["Conversas"])
    mudou_etapa = fluxo.etapa_do_status(atual.get("status")) != st.session_state.get("etapa")
    mudou_atendimento = bool(conversa) and conversa["atendimento"] != st.session_state.get("atendimento")
    ids_na_tela = {m.get("id") for m in st.session_state.get("historico", [])}
    mensagem_nova = bool(conversa) and any(m.get("id") and m["id"] not in ids_na_tela for m in conversa["historico"])
    if mudou_etapa or mudou_atendimento or mensagem_nova:
        st.session_state.novidade = atual
        st.rerun(scope="app")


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

# Houve novidade enquanto o chat estava aberto: recarrega a conversa da planilha.
if st.session_state.get("novidade"):
    abrir_conversa(st.session_state.pop("novidade"), planilha)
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
            candidato = buscar_candidato(codigo)  # dados de teste do código, se a planilha não responder
        if candidato:
            recomecar()
            abrir_conversa(candidato, planilha)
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
    if st.session_state.get("conversa_terminou") and not st.session_state.get("resumo_salvo") and not st.session_state.get("erro_resumo"):
        with st.spinner("Enviando suas respostas para o recrutador..."):
            finalizar_pre_entrevista(happy, planilha)
    if st.session_state.get("resumo_salvo") and st.session_state.get("etapa") == "aguardando":
        st.caption("✓ Suas respostas foram enviadas ao recrutador. Pode deixar esta conversa aberta: se houver novidade, ela aparece aqui.")
    reserva = st.session_state.get("reserva")
    if reserva:
        st.caption(f"✓ Entrevista registrada na agenda: {reserva.get('dia_da_semana', '')}, {reserva['data']} às {reserva['horario']}.")

    if planilha:
        verificar_novidades(planilha)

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
