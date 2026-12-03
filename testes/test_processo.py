"""Módulo Processo: as regras do processo seletivo (com a planilha e a Happy de mentira)."""

import pytest

from conftest import HappyFalsa, dia_futuro
from happy.processo import decisoes
from happy.processo.conversa import (
    abrir_conversa, aguardando_resposta_da_equipe, enviar_mensagem_da_etapa, enviar_mensagem_do_recrutador,
    mesclar, mudar_atendimento, nova_mensagem, salvar, verificar_novidades,
)
from happy.processo.emails import email_simulado, limpar_motivo
from happy.processo.ferramentas import EstadoDasFerramentas, criar_ferramentas
from happy.processo.pre_entrevista import concluir_pre_entrevista, organizar_resumo
from happy.status import AGENDADA, AGUARDANDO_DECISAO, CONVIDADO, EM_PRE, ENCAMINHADO, NAO_SEGUE


# ---------------------------------------------------------------- pré-entrevista
def test_requisito_nao_atendido_sempre_vira_alerta():
    resumo, alertas = organizar_resumo({"ensino_medio": "não atendido", "escala_6x1": "atendido", "alertas": []})
    assert [a["tipo"] for a in alertas] == ["requisito_nao_atendido"]
    assert "ensino médio" in resumo["alertas"]


def test_nao_duplica_alerta_que_a_ia_ja_criou():
    _, alertas = organizar_resumo({"ensino_medio": "não atendido", "alertas": [
        {"tipo": "requisito_nao_atendido", "descricao": "Ensino médio incompleto"}]})
    assert len(alertas) == 1


def test_concluir_grava_resumo_alertas_e_status(planilha):
    previa = concluir_pre_entrevista(planilha, "MAR-002", {"escala_6x1": "atendido", "alertas": []})
    assert previa["alertas"] == "nenhum"
    assert planilha.resumo_do_candidato("MAR-002") is not None
    assert planilha.buscar_candidato("MAR-002")["status"] == AGUARDANDO_DECISAO


def test_pedido_de_pessoa_encaminha_ao_recrutador(planilha):
    concluir_pre_entrevista(planilha, "MAR-002", {"alertas": [{"tipo": "pedido_de_pessoa", "descricao": "x"}]})
    assert planilha.buscar_candidato("MAR-002")["status"] == ENCAMINHADO


def test_concluir_funciona_sem_planilha():
    assert concluir_pre_entrevista(None, "ANA-001", {"alertas": []})["lista_alertas"] == []


# ---------------------------------------------------------------- conversa
def test_mesclar_nao_perde_nem_repete_mensagens():
    a, b, c = nova_mensagem("model", "Oi"), nova_mensagem("user", "Oi!"), nova_mensagem("model", "Carla aqui")
    assert [m["texto"] for m in mesclar([a, c], [a, b])] == ["Oi", "Oi!", "Carla aqui"]


def test_primeira_conversa_pede_abertura_e_marca_em_pre_entrevista(planilha):
    marina = planilha.buscar_candidato("MAR-002")
    conversa = abrir_conversa(planilha, marina)
    assert conversa["etapa"] == "pre_entrevista" and conversa["historico"][-1]["texto"] == "#INICIAR"
    assert planilha.buscar_candidato("MAR-002")["status"] == EM_PRE


def test_conversa_retomada_na_mesma_etapa_nao_repete_abertura(planilha, ana):
    salvar(planilha, ana, "aguardando", [nova_mensagem("model", "Suas respostas estão com o recrutador")])
    conversa = abrir_conversa(planilha, ana)
    assert conversa["historico"][-1]["texto"] == "Suas respostas estão com o recrutador"


def test_etapa_nova_pede_mensagem_da_happy(planilha, ana):
    salvar(planilha, ana, "aguardando", [nova_mensagem("model", "Oi")])
    planilha.atualizar_status_candidato("ANA-001", CONVIDADO)
    conversa = abrir_conversa(planilha, planilha.buscar_candidato("ANA-001"))
    assert conversa["etapa"] == "agendamento" and conversa["historico"][-1]["texto"] == "#INICIAR"


def test_novidades_detecta_decisao_e_mensagem_da_recrutadora(planilha, ana):
    _, historico = salvar(planilha, ana, "aguardando", [nova_mensagem("model", "Oi")])
    assert verificar_novidades(planilha, "ANA-001", "aguardando", "happy", historico) is None
    enviar_mensagem_do_recrutador(planilha, ana, "Oi, Ana! Aqui é a Carla.")
    assert verificar_novidades(planilha, "ANA-001", "aguardando", "happy", historico) is not None


def test_recrutadora_assume_e_a_happy_pausa(planilha, ana, happy_falsa):
    enviar_mensagem_do_recrutador(planilha, ana, "Oi, Ana! Aqui é a Carla.")
    conversa = planilha.carregar_conversa("ANA-001")
    assert conversa["atendimento"] == "humano" and conversa["historico"][-1]["autor"] == "recrutador"
    assert not enviar_mensagem_da_etapa(happy_falsa, planilha, ana, CONVIDADO)  # a Happy não fala por cima
    salvar(planilha, ana, "aguardando", conversa["historico"] + [nova_mensagem("user", "Obrigada, Carla")])
    assert aguardando_resposta_da_equipe(planilha.carregar_conversa("ANA-001"))
    mudar_atendimento(planilha, ana, "happy")
    assert planilha.carregar_conversa("ANA-001")["atendimento"] == "happy"


def test_mensagem_da_etapa_tira_a_marca_de_fim(planilha, ana):
    happy = HappyFalsa("Oi, Ana! Boa notícia. [FIM]")
    assert enviar_mensagem_da_etapa(happy, planilha, ana, CONVIDADO, observacao="teste")
    ultima = planilha.carregar_conversa("ANA-001")["historico"][-1]
    assert ultima["texto"] == "Oi, Ana! Boa notícia." and ultima["proativa"]
    assert "Observação do recrutador para esta mensagem: teste" in happy.chamadas[0]["instrucoes"]


# ---------------------------------------------------------------- decisões do recrutador
def test_convidar_muda_status_e_avisa(planilha, ana, happy_falsa):
    planilha.salvar_resumo("ANA-001", {})
    aviso = decisoes.convidar(planilha, ana, happy=happy_falsa)
    assert planilha.buscar_candidato("ANA-001")["status"] == CONVIDADO
    assert "já mandou mensagem" in aviso


def test_nao_seguir_exige_motivo(planilha, ana):
    planilha.salvar_resumo("ANA-001", {})
    with pytest.raises(ValueError):
        decisoes.nao_seguir(planilha, ana, "   ")
    decisoes.nao_seguir(planilha, ana, "Buscamos ensino médio completo")
    assert planilha.buscar_candidato("ANA-001")["status"] == NAO_SEGUE


def test_decisao_e_gravada_mesmo_se_o_gemini_falhar(planilha, ana):
    class HappyQueFalha(HappyFalsa):
        def responder(self, *args, **kwargs):
            raise RuntimeError("Gemini fora do ar")

    planilha.salvar_resumo("ANA-001", {})
    aviso = decisoes.convidar(planilha, ana, happy=HappyQueFalha())
    assert planilha.buscar_candidato("ANA-001")["status"] == CONVIDADO and "quando o candidato abrir" in aviso


def test_desfazer_e_cancelar(planilha, ana):
    planilha.salvar_resumo("ANA-001", {})
    decisoes.convidar(planilha, ana)
    decisoes.desfazer_decisao(planilha, ana)
    assert planilha.buscar_candidato("ANA-001")["status"] == AGUARDANDO_DECISAO
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    decisoes.cancelar_agendamento(planilha, ana)
    assert planilha.buscar_candidato("ANA-001")["status"] == CONVIDADO


# ---------------------------------------------------------------- ferramentas da IA
def _por_nome(funcoes):
    return {f.__name__: f for f in funcoes}


def test_sem_ferramentas_na_pre_entrevista(planilha):
    assert criar_ferramentas(planilha, "ANA-001", "pre_entrevista", EstadoDasFerramentas()) is None


def test_reservar_pela_ferramenta_avisa_que_virou_agendado(planilha):
    estado = EstadoDasFerramentas()
    ferramentas = _por_nome(criar_ferramentas(planilha, "ANA-001", "agendamento", estado))
    primeiro = ferramentas["listar_horarios_livres"]()["horarios"][0]
    resultado = ferramentas["reservar_horario"](primeiro["data"], primeiro["horario"])
    assert resultado["ok"] and estado.mudou_para_agendado and estado.reserva["horario"] == primeiro["horario"]
    assert planilha.buscar_candidato("ANA-001")["status"] == AGENDADA


def test_remarcar_pela_ferramenta_gera_aviso_informativo(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    ferramentas = _por_nome(criar_ferramentas(planilha, "ANA-001", "agendado", EstadoDasFerramentas()))
    assert ferramentas["remarcar_horario"](dia_futuro(11), "10:00")["ok"]
    assert planilha.ler_tudo(("Alertas",))["Alertas"][-1]["tipo"] == "remarcou"


def test_pedido_ao_recrutador_nao_duplica_e_tipo_desconhecido_vira_pedido_de_pessoa(planilha):
    estado = EstadoDasFerramentas()
    registrar = _por_nome(criar_ferramentas(planilha, "ANA-001", "aguardando", estado))["registrar_pedido_ao_recrutador"]
    registrar("desistencia", "não quer mais a vaga")
    registrar("desistencia", "não quer mais a vaga")
    registrar("tipo_inventado", "quer falar com alguém")
    tipos = [a["tipo"] for a in planilha.ler_tudo(("Alertas",))["Alertas"]]
    assert tipos == ["desistencia", "pedido_de_pessoa"]


def test_ferramenta_com_planilha_fora_do_ar_nao_quebra_a_conversa(planilha):
    def falha(*args, **kwargs):
        raise RuntimeError("planilha fora do ar")

    planilha.horarios_livres = falha
    erros = []
    ferramentas = _por_nome(criar_ferramentas(planilha, "ANA-001", "agendamento", EstadoDasFerramentas(),
                                              ao_falhar=lambda erro, onde: erros.append(onde)))
    assert ferramentas["listar_horarios_livres"]()["ok"] is False and erros == ["Agenda (listar)"]


# ---------------------------------------------------------------- e-mails
def test_motivo_vira_uma_frase_bem_pontuada():
    assert limpar_motivo("nesse momento, buscamos ensino médio..") == "Nesse momento, buscamos ensino médio."
    assert limpar_motivo("") == ""


def test_emails_de_cada_etapa():
    assert "Oi, Ana!" in email_simulado("Ana Souza", CONVIDADO)[1]
    confirmado = email_simulado("Ana Souza", AGENDADA, horario={"data": dia_futuro(10), "horario": "10:00",
                                                                "loja": "Shopping"})
    assert dia_futuro(10) in confirmado[1]
    assert "Buscamos ensino médio completo." in email_simulado("Ana Souza", NAO_SEGUE, "buscamos ensino médio completo")[1]
    assert email_simulado("Ana Souza", AGUARDANDO_DECISAO) is None


# ---------------------------------------------------------------- modo de teste (falhas simuladas, testes 12 e 13)
def test_planilha_fora_do_ar_nao_impede_abrir_a_conversa():
    from happy.dados import PlanilhaForaDoAr, PlanilhaIndisponivel

    erros = []
    conversa = abrir_conversa(PlanilhaForaDoAr(), {"codigo": "ANA-001", "nome": "Ana Souza"},
                              ao_falhar=lambda erro, onde: erros.append(type(erro)))
    assert conversa["etapa"] == "pre_entrevista" and conversa["historico"][-1]["texto"] == "#INICIAR"
    assert erros == [PlanilhaIndisponivel]


def test_planilha_fora_do_ar_avisa_ao_salvar_o_resumo():
    from happy.dados import PlanilhaForaDoAr, PlanilhaIndisponivel

    with pytest.raises(PlanilhaIndisponivel):
        concluir_pre_entrevista(PlanilhaForaDoAr(), "ANA-001", {"alertas": []})


def test_gemini_fora_do_ar_simulado_falha_como_o_real(planilha, ana):
    from happy.ia import HappyForaDoAr, HappyIndisponivel

    with pytest.raises(HappyIndisponivel):
        HappyForaDoAr().responder("instruções", [])
    planilha.salvar_resumo("ANA-001", {})
    assert "quando o candidato abrir" in decisoes.convidar(planilha, ana, happy=HappyForaDoAr())
