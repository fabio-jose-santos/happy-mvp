"""Tela do painel do recrutador.

Mostra os candidatos, o resumo de cada pré-entrevista e os alertas em destaque.
O recrutador decide com os botões Convidar e Não seguir, cuida da agenda e pode
assumir a conversa com o candidato.

Esta tela só cuida do que aparece na página. As ações ficam em happy/processo
(decisoes.py e conversa.py) e a leitura/gravação em happy/dados.
No MVP, o painel fica aberto para os avaliadores e os e-mails são simulados.
"""

from datetime import datetime, time

import streamlit as st

from happy.arquivos import carregar_vaga
from happy.datas import FUSO, NUNCA, dia_da_semana, ja_passou, quando
from happy.processo import decisoes
from happy.processo.conversa import aguardando_resposta_da_equipe, enviar_mensagem_do_recrutador, mudar_atendimento
from happy.processo.emails import email_simulado
from happy.status import AGENDADA, AGUARDANDO_PRE, CONVIDADO, EM_PRE, NAO_SEGUE, PODE_DECIDIR, normalizar_status
from telas.conexoes import criar_happy, obter_planilha
from telas.textos import CAMPOS_DO_RESUMO, NOME_DO_ALERTA, NOME_DO_STATUS


def guardar_aviso(texto: str):
    st.session_state.aviso_painel = texto


def executar(funcao, aviso: str = "", escrevendo: bool = False):
    """Roda uma ação; se der certo, mostra o aviso e recarrega o painel.

    Se a função devolver um texto, ele vira o aviso. escrevendo=True mostra
    "A Happy está escrevendo..." enquanto a Happy manda mensagem ao candidato.
    """
    deu_certo = False
    try:
        if escrevendo:
            with st.spinner("A Happy está escrevendo para o candidato..."):
                resultado = funcao()
        else:
            resultado = funcao()
        aviso = resultado if isinstance(resultado, str) else aviso
        deu_certo = True
    except ValueError as erro:  # regra do negócio (ex.: horário repetido, motivo vazio)
        st.error(str(erro))
    except Exception as erro:
        st.error("Não foi possível gravar na planilha agora. Tente de novo em alguns instantes.")
        st.caption(f"Detalhe técnico: {type(erro).__name__}: {str(erro)[:300]}")
    if deu_certo:
        if aviso:
            guardar_aviso(aviso)
        st.rerun()


def mostrar_resumo(resumo: dict):
    linhas = [f"- **{rotulo}:** {resumo.get(campo) or 'não informado'}" for campo, rotulo in CAMPOS_DO_RESUMO]
    st.markdown("\n".join(linhas))
    st.caption(f"Pré-entrevista feita em {resumo.get('data', '?')}. Resumo gerado pela Happy a partir da conversa.")


def mostrar_candidato(planilha, candidato: dict, dados: dict):
    codigo = candidato.get("codigo", "").upper()
    status = normalizar_status(candidato.get("status"))
    resumos = [r for r in dados["Resumos"] if r.get("codigo", "").upper() == codigo]
    resumo = resumos[-1] if resumos else None
    alertas = [a for a in dados["Alertas"] if a.get("codigo", "").upper() == codigo and a.get("resolvido", "").lower() != "sim"]
    horario = next(
        (h for h in dados["Agenda"] if h.get("codigo_candidato", "").upper() == codigo and h.get("status", "").lower() == "reservado"),
        None,
    )
    conversas = [c for c in dados["Conversas"] if c.get("codigo", "").upper() == codigo]

    with st.container(border=True):
        st.markdown(f"#### {candidato.get('nome', codigo)} · `{codigo}`")
        st.caption(f"{candidato.get('vaga', '')} · {candidato.get('loja', '')}")
        st.markdown(f"**Situação:** {NOME_DO_STATUS.get(status, status)}")
        if horario:
            st.success(f"📅 Entrevista com o gerente: {horario['data']} às {horario['horario']}")

        for alerta in alertas:
            col_alerta, col_botao = st.columns([4, 1])
            col_alerta.warning(
                f"⚠️ **{NOME_DO_ALERTA.get(alerta.get('tipo'), alerta.get('tipo'))}:** {alerta.get('descricao', '')}  \n"
                f"_{alerta.get('data_hora', '')}_"
            )
            if col_botao.button("Resolvido", key=f"resolver-{alerta['_linha']}", help="Marca o alerta como resolvido"):
                executar(lambda: planilha.resolver_alerta(alerta["_linha"]), "Alerta marcado como resolvido.")

        if resumo:
            with st.expander("Resumo da pré-entrevista", expanded=status in PODE_DECIDIR):
                mostrar_resumo(resumo)
                if resumo.get("decisao") and resumo.get("decisao") != "pendente":
                    motivo = f" Motivo: {resumo['motivo_decisao']}" if resumo.get("motivo_decisao") else ""
                    st.caption(f"Decisão registrada: {resumo['decisao']}.{motivo}")
        elif status in (AGUARDANDO_PRE, EM_PRE):
            st.caption("A pré-entrevista ainda não foi concluída.")

        if status in PODE_DECIDIR and resumo:
            with st.form(f"decisao-{codigo}"):
                st.markdown("**Sua decisão**")
                motivo = st.text_area(
                    "Motivo (obrigatório para 'Não seguir')",
                    placeholder="Ex.: Neste momento, buscamos pessoas com ensino médio completo.",
                    help="No caso de 'Não seguir', esta frase vai para o candidato, no e-mail e na conversa com a Happy. "
                    "Escreva como se falasse com ele: objetiva e respeitosa.",
                )
                col1, col2 = st.columns(2)
                convidar = col1.form_submit_button("✅ Convidar para entrevista", type="primary", use_container_width=True)
                nao_seguir = col2.form_submit_button("Não seguir", use_container_width=True)
            if convidar:
                executar(lambda: decisoes.convidar(planilha, candidato, motivo, criar_happy()), escrevendo=True)
            if nao_seguir:
                executar(lambda: decisoes.nao_seguir(planilha, candidato, motivo, criar_happy()), escrevendo=True)

        if status == AGENDADA:
            if st.button("Cancelar agendamento", key=f"cancelar-{codigo}",
                         help="Libera o horário. A Happy pede desculpas ao candidato e oferece novos horários."):
                executar(lambda: decisoes.cancelar_agendamento(planilha, candidato, criar_happy()), escrevendo=True)
        elif status in (CONVIDADO, NAO_SEGUE):
            if st.button("Desfazer decisão", key=f"desfazer-{codigo}",
                         help="Volta o candidato para 'Aguardando sua decisão'. Use se clicou errado. "
                         "A mensagem que a Happy já mandou continua na conversa."):
                executar(lambda: decisoes.desfazer_decisao(planilha, candidato))

        email = email_simulado(candidato.get("nome", ""), status, (resumo or {}).get("motivo_decisao", ""), horario)
        if email:
            with st.expander("📧 E-mail enviado ao candidato (simulado)"):
                st.markdown(f"**Assunto:** {email[0]}")
                st.markdown(email[1].replace("\n", "  \n"))  # mantém as quebras de linha

        mostrar_conversa(planilha, candidato, planilha.carregar_conversa(codigo, conversas) if conversas else None)


def mostrar_conversa(planilha, candidato: dict, conversa):
    """A conversa do candidato, com a opção de a recrutadora assumir e responder."""
    codigo = candidato["codigo"]
    humano = bool(conversa) and conversa["atendimento"] == "humano"
    visiveis = [m for m in (conversa["historico"] if conversa else []) if not m.get("oculta")]
    titulo = f"💬 Conversa ({len(visiveis)} mensagens)"
    if humano:
        titulo += " · 🧑‍💼 você está atendendo"
    if aguardando_resposta_da_equipe(conversa):
        titulo += " · ⏳ candidato aguardando resposta"
    with st.expander(titulo, expanded=humano):
        if not visiveis:
            st.caption("O candidato ainda não conversou com a Happy.")
        for mensagem in visiveis[-30:]:
            if mensagem.get("autor") == "recrutador":
                quem, avatar = "Você (recrutadora)", "🧑‍💼"
            elif mensagem["role"] == "model":
                quem, avatar = "Happy", "💬"
            else:
                quem, avatar = candidato.get("nome", "Candidato"), "🙂"
            with st.chat_message("assistant" if mensagem["role"] == "model" else "user", avatar=avatar):
                st.caption(f"{quem} · {mensagem.get('quando', '')}")
                st.markdown(mensagem["texto"])

        st.markdown("**Atendimento**")
        if humano:
            st.caption("A Happy está em pausa nesta conversa. O que você escrever aparece no chat do candidato.")
        else:
            st.caption("A Happy está respondendo. Se precisar, assuma a conversa: a Happy pausa e você responde.")
        with st.form(f"responder-{codigo}", clear_on_submit=True):
            resposta = st.text_area("Escrever ao candidato", placeholder="Ex.: Oi, Ana! Aqui é a Carla, do R&S...")
            enviar = st.form_submit_button("Enviar mensagem (assume a conversa)" if not humano else "Enviar mensagem")
        if enviar:
            if not resposta.strip():
                st.error("Escreva a mensagem antes de enviar.")
            else:
                executar(lambda: enviar_mensagem_do_recrutador(planilha, candidato, resposta),
                         f"Mensagem enviada para {candidato.get('nome')}. A Happy está em pausa nesta conversa.")
        if humano:
            if st.button("🤖 Devolver a conversa para a Happy", key=f"devolver-{codigo}"):
                executar(lambda: mudar_atendimento(planilha, candidato, "happy"),
                         f"A Happy voltou a atender {candidato.get('nome')}.")
        elif st.button("🧑‍💼 Assumir sem escrever agora", key=f"assumir-{codigo}",
                       help="Pausa a Happy. Útil quando o candidato pediu para falar com uma pessoa."):
            executar(lambda: mudar_atendimento(planilha, candidato, "humano"),
                     f"Você assumiu a conversa com {candidato.get('nome')}. A Happy está em pausa.")


# ---------------------------------------------------------------- tela
st.title("📋 Painel do recrutador")
st.caption(
    "Aqui o recrutador lê o resumo de cada pré-entrevista e decide quem segue. "
    "A Happy organiza as informações, mas nunca aprova nem reprova ninguém."
)
st.info("Protótipo acadêmico: no MVP, o painel fica aberto para os avaliadores e os e-mails são simulados.")

planilha, (icone, situacao, detalhe) = obter_planilha()
if not planilha:
    st.error(f"Planilha: {icone} {situacao}. O painel precisa da planilha configurada nos secrets.")
    if detalhe:
        st.code(detalhe[:1500])
    st.stop()

if st.session_state.get("aviso_painel"):
    st.success(st.session_state.pop("aviso_painel"))

st.button("🔄 Atualizar painel")

try:
    dados = planilha.ler_tudo()
except Exception as erro:
    st.error("Não foi possível ler a planilha agora. Clique em 'Atualizar painel' em alguns instantes.")
    st.caption(f"Detalhe técnico: {type(erro).__name__}: {str(erro)[:300]}")
    st.stop()

candidatos = dados["Candidatos"]
status_de = [normalizar_status(c.get("status")) for c in candidatos]
col1, col2, col3, col4 = st.columns(4)
col1.metric("Aguardando decisão", sum(s in PODE_DECIDIR for s in status_de))
col2.metric("Convidados", sum(s == CONVIDADO for s in status_de))
col3.metric("Entrevistas agendadas", sum(s == AGENDADA for s in status_de))
col4.metric("Não seguem", sum(s == NAO_SEGUE for s in status_de))

# Conversas que a recrutadora assumiu e em que o candidato está esperando resposta.
esperando = [
    c.get("nome", c.get("codigo")) for c in candidatos
    if aguardando_resposta_da_equipe(planilha.carregar_conversa(c.get("codigo", ""), dados["Conversas"]))
]
if esperando:
    st.warning(f"🧑‍💼 Aguardando a sua resposta no chat: {', '.join(esperando)}")

st.subheader("Candidatos")
# Primeiro quem precisa de decisão; depois o resto, na ordem da planilha.
for candidato in sorted(candidatos, key=lambda c: normalizar_status(c.get("status")) not in PODE_DECIDIR):
    mostrar_candidato(planilha, candidato, dados)

st.subheader("Agenda do gerente")
horarios = sorted(dados["Agenda"], key=lambda h: quando(h) or NUNCA)
livres_futuros = [h for h in horarios if h.get("status", "").lower() == "livre" and not ja_passou(h)]
convidados = sum(s == CONVIDADO for s in status_de)
if convidados and not livres_futuros:
    st.error("Há candidatos convidados, mas nenhum horário livre na agenda. Adicione horários abaixo.")
elif len(livres_futuros) < 2:
    st.warning("A agenda está quase sem horários livres. Que tal adicionar mais?")

if horarios:
    tabela = [
        {
            "Dia": dia_da_semana(h),
            "Data": h.get("data"),
            "Horário": h.get("horario"),
            "Gerente": h.get("gerente"),
            "Situação": "já passou" if ja_passou(h) and h.get("status", "").lower() == "livre" else h.get("status"),
            "Candidato": h.get("codigo_candidato"),
        }
        for h in horarios
    ]
    st.dataframe(tabela, use_container_width=True, hide_index=True)
else:
    st.caption("Nenhum horário cadastrado na aba Agenda.")

with st.expander("➕ Adicionar horário"):
    vaga = carregar_vaga()
    with st.form("novo-horario", clear_on_submit=True):
        col1, col2 = st.columns(2)
        dia = col1.date_input("Data", min_value=datetime.now(FUSO).date(), format="DD/MM/YYYY")
        hora = col2.time_input("Horário", value=time(10, 0), step=1800)
        gerente = st.text_input("Gerente", value="Gerente da loja")
        adicionar = st.form_submit_button("Adicionar à agenda", type="primary")
    if adicionar:
        novo = {"data": dia.strftime("%d/%m/%Y"), "horario": hora.strftime("%H:%M")}
        if ja_passou(novo):
            st.error("Esse horário já passou. Escolha uma data e um horário no futuro.")
        else:
            executar(
                lambda: planilha.adicionar_horario(novo["data"], novo["horario"], gerente.strip() or "Gerente da loja",
                                                   vaga["loja_curta"]),
                f"Horário {dia_da_semana(novo)}, {novo['data']} às {novo['horario']} adicionado.",
            )

livres = [h for h in horarios if h.get("status", "").lower() == "livre"]
if livres:
    with st.expander("➖ Remover horário livre"):
        opcoes = {f"{dia_da_semana(h)}, {h['data']} às {h['horario']}": h for h in livres}
        escolhido = st.selectbox("Horário", list(opcoes))
        if st.button("Remover da agenda"):
            alvo = opcoes[escolhido]
            executar(lambda: planilha.remover_horario(alvo["data"], alvo["horario"]), f"Horário {escolhido} removido.")

st.divider()
with st.expander("🔁 Reiniciar demonstração"):
    st.write(
        "Volta tudo ao início: todos os candidatos ficam aguardando a pré-entrevista, "
        "todos os horários ficam livres e as abas Resumos, Alertas e Conversas são apagadas."
    )
    confirmado = st.checkbox("Entendi que os dados da demonstração serão apagados")
    if st.button("Reiniciar demonstração", disabled=not confirmado):
        executar(planilha.reiniciar_demonstracao, "Demonstração reiniciada.")
