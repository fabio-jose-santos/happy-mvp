"""Painel do recrutador.

Mostra os candidatos, o resumo de cada pré-entrevista e os alertas em destaque.
O recrutador decide com os botões Convidar e Não seguir; a decisão vai para a
planilha e a Happy passa a tratar o candidato na etapa certa (agendamento ou retorno).
No MVP, o painel fica aberto para os avaliadores e os e-mails são simulados.
"""

import streamlit as st

from happy import fluxo
from happy.conexoes import obter_planilha


def guardar_aviso(texto: str):
    st.session_state.aviso_painel = texto


def decidir(planilha, candidato: dict, decisao: str, motivo: str):
    """Grava a decisão no resumo e muda o status do candidato."""
    codigo = candidato["codigo"]
    if decisao == "convidar":
        planilha.registrar_decisao(codigo, "convidar", motivo)
        planilha.atualizar_status_candidato(codigo, fluxo.CONVIDADO)
        guardar_aviso(f"{candidato['nome']} foi convidado(a). Quando entrar no chat, a Happy vai oferecer os horários.")
    else:
        planilha.registrar_decisao(codigo, "nao seguir", motivo)
        planilha.atualizar_status_candidato(codigo, fluxo.NAO_SEGUE)
        guardar_aviso(f"Decisão registrada. Quando {candidato['nome']} entrar no chat, a Happy dará o retorno.")


def mostrar_resumo(resumo: dict):
    linhas = [f"- **{rotulo}:** {resumo.get(campo) or 'não informado'}" for campo, rotulo in fluxo.CAMPOS_DO_RESUMO]
    st.markdown("\n".join(linhas))
    st.caption(f"Pré-entrevista feita em {resumo.get('data', '?')}. Resumo gerado pela Happy a partir da conversa.")


def mostrar_candidato(planilha, candidato: dict, dados: dict):
    codigo = candidato.get("codigo", "").upper()
    status = fluxo.normalizar_status(candidato.get("status"))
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
        st.markdown(f"**Situação:** {fluxo.NOME_DO_STATUS.get(status, status)}")
        if horario:
            st.success(f"📅 Entrevista com o gerente: {horario['data']} às {horario['horario']}")

        for alerta in alertas:
            st.warning(f"⚠️ **{fluxo.NOME_DO_ALERTA.get(alerta.get('tipo'), alerta.get('tipo'))}:** {alerta.get('descricao', '')}")

        if resumo:
            with st.expander("Resumo da pré-entrevista", expanded=status in fluxo.PODE_DECIDIR):
                mostrar_resumo(resumo)
                if resumo.get("decisao") and resumo.get("decisao") != "pendente":
                    motivo = f" Motivo: {resumo['motivo_decisao']}" if resumo.get("motivo_decisao") else ""
                    st.caption(f"Decisão registrada: {resumo['decisao']}.{motivo}")
        elif status in (fluxo.AGUARDANDO_PRE, fluxo.EM_PRE):
            st.caption("A pré-entrevista ainda não foi concluída.")

        if status in fluxo.PODE_DECIDIR and resumo:
            with st.form(f"decisao-{codigo}"):
                st.markdown("**Sua decisão**")
                motivo = st.text_area(
                    "Motivo (obrigatório para 'Não seguir')",
                    placeholder="Ex.: neste momento buscamos pessoas com ensino médio completo.",
                    help="No caso de 'Não seguir', este texto é enviado ao candidato. Escreva de forma objetiva e respeitosa.",
                )
                col1, col2 = st.columns(2)
                convidar = col1.form_submit_button("✅ Convidar para entrevista", type="primary", use_container_width=True)
                nao_seguir = col2.form_submit_button("Não seguir", use_container_width=True)
            if convidar or nao_seguir:
                if nao_seguir and not motivo.strip():
                    st.error("Escreva o motivo antes de clicar em 'Não seguir'.")
                else:
                    gravou = False
                    try:
                        decidir(planilha, candidato, "convidar" if convidar else "nao seguir", motivo.strip())
                        gravou = True
                    except Exception as erro:
                        st.error("Não foi possível gravar a decisão agora. Tente de novo em alguns instantes.")
                        st.caption(f"Detalhe técnico: {type(erro).__name__}: {str(erro)[:300]}")
                    if gravou:
                        st.rerun()

        email = fluxo.email_simulado(candidato.get("nome", ""), status, (resumo or {}).get("motivo_decisao", ""), horario)
        if email:
            with st.expander("📧 E-mail enviado ao candidato (simulado)"):
                st.markdown(f"**Assunto:** {email[0]}\n\n{email[1]}")

        if conversas:
            with st.expander(f"💬 Conversas registradas ({len(conversas)})"):
                for conversa in reversed(conversas):
                    st.caption(
                        f"Início: {conversa.get('inicio')} · etapa: {conversa.get('etapa')} · "
                        f"{conversa.get('mensagens')} mensagens · última atualização: {conversa.get('atualizado_em')}"
                    )
                    st.text(conversa.get("transcricao") or "(sem mensagens)")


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
status_de = [fluxo.normalizar_status(c.get("status")) for c in candidatos]
col1, col2, col3, col4 = st.columns(4)
col1.metric("Aguardando decisão", sum(s in fluxo.PODE_DECIDIR for s in status_de))
col2.metric("Convidados", sum(s == fluxo.CONVIDADO for s in status_de))
col3.metric("Entrevistas agendadas", sum(s == fluxo.AGENDADA for s in status_de))
col4.metric("Não seguem", sum(s == fluxo.NAO_SEGUE for s in status_de))

st.subheader("Candidatos")
# Primeiro quem precisa de decisão; depois o resto, na ordem da planilha.
for candidato in sorted(candidatos, key=lambda c: fluxo.normalizar_status(c.get("status")) not in fluxo.PODE_DECIDIR):
    mostrar_candidato(planilha, candidato, dados)

st.subheader("Agenda do gerente")
agenda = [{k: v for k, v in h.items() if not k.startswith("_")} for h in dados["Agenda"]]
if agenda:
    st.dataframe(agenda, use_container_width=True, hide_index=True)
else:
    st.caption("Nenhum horário cadastrado na aba Agenda.")

st.divider()
with st.expander("🔁 Reiniciar demonstração"):
    st.write(
        "Volta tudo ao início: todos os candidatos ficam aguardando a pré-entrevista, "
        "todos os horários ficam livres e as abas Resumos, Alertas e Conversas são apagadas."
    )
    confirmado = st.checkbox("Entendi que os dados da demonstração serão apagados")
    if st.button("Reiniciar demonstração", disabled=not confirmado):
        reiniciou = False
        try:
            planilha.reiniciar_demonstracao()
            reiniciou = True
        except Exception as erro:
            st.error("Não foi possível reiniciar agora. Tente de novo em alguns instantes.")
            st.caption(f"Detalhe técnico: {type(erro).__name__}: {str(erro)[:300]}")
        if reiniciou:
            guardar_aviso("Demonstração reiniciada.")
            st.rerun()
