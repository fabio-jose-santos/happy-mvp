"""Módulo Dados: leitura e gravação em cada aba (com a planilha de mentira)."""

import pytest

from conftest import dia_futuro
from happy.status import AGENDADA, CONVIDADO, STATUS_INICIAL


def test_busca_candidato_sem_diferenciar_maiusculas(planilha):
    assert planilha.buscar_candidato(" ana-001 ")["nome"] == "Ana Souza"
    assert planilha.buscar_candidato("XYZ-999") is None


def test_atualiza_status(planilha):
    planilha.atualizar_status_candidato("MAR-002", "em pre-entrevista")
    assert planilha.buscar_candidato("MAR-002")["status"] == "em pre-entrevista"


def test_horarios_livres_sem_os_que_ja_passaram_e_em_ordem(planilha):
    livres = planilha.horarios_livres()
    assert [(h["data"], h["horario"]) for h in livres] == [
        (dia_futuro(10), "10:00"), (dia_futuro(10), "15:00"), (dia_futuro(11), "10:00")]
    assert all(h["dia_da_semana"] for h in livres)


def test_reserva_e_horario_disputado(planilha):
    reserva = planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    assert reserva["ok"] and planilha.buscar_candidato("ANA-001")["status"] == AGENDADA
    outra = planilha.reservar_horario("MAR-002", dia_futuro(10), "10:00")
    assert not outra["ok"] and "reservado por outra pessoa" in outra["motivo"]


def test_nao_reserva_horario_que_passou_ou_nao_existe(planilha):
    assert not planilha.reservar_horario("PED-003", "01/01/2020", "10:00")["ok"]
    assert not planilha.reservar_horario("PED-003", "31/12/2099", "23:00")["ok"]


def test_quem_ja_tem_horario_nao_reserva_outro(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    segunda = planilha.reservar_horario("ANA-001", dia_futuro(10), "15:00")
    assert segunda["ok"] and segunda["horario"] == "10:00"


def test_remarcar_troca_e_libera_o_antigo(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    resultado = planilha.remarcar_horario("ANA-001", dia_futuro(11), "10:00")
    assert resultado["ok"] and resultado["anterior"] == f"{dia_futuro(10)} às 10:00"
    assert planilha.horario_do_candidato("ANA-001")["data"] == dia_futuro(11)
    assert any(h["data"] == dia_futuro(10) and h["horario"] == "10:00" for h in planilha.horarios_livres())


def test_cancelar_reserva_volta_para_convidado(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    planilha.cancelar_reserva("ANA-001")
    assert planilha.horario_do_candidato("ANA-001") is None
    assert planilha.buscar_candidato("ANA-001")["status"] == CONVIDADO


def test_adicionar_e_remover_horario(planilha):
    planilha.adicionar_horario(dia_futuro(20), "09:00", "Gerente da loja", "Loja")
    with pytest.raises(ValueError):
        planilha.adicionar_horario(dia_futuro(20), "09:00", "Gerente da loja", "Loja")
    planilha.remover_horario(dia_futuro(20), "09:00")
    assert all(h["data"] != dia_futuro(20) for h in planilha.horarios_livres())


def test_nao_remove_horario_reservado(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    with pytest.raises(ValueError):
        planilha.remover_horario(dia_futuro(10), "10:00")


def test_resumo_decisao_e_alertas(planilha):
    planilha.salvar_resumo("ANA-001", {"escala_6x1": "atendido", "alertas": "nenhum"})
    assert planilha.resumo_do_candidato("ANA-001")["decisao"] == "pendente"
    planilha.registrar_decisao("ANA-001", "nao seguir", "Buscamos ensino médio completo")
    assert planilha.resumo_do_candidato("ANA-001")["motivo_decisao"] == "Buscamos ensino médio completo"
    planilha.registrar_alerta("ANA-001", "remarcar", "quer outro dia")
    alerta = planilha.ler_tudo(("Alertas",))["Alertas"][-1]
    planilha.resolver_alerta(alerta["_linha"])
    assert planilha.ler_tudo(("Alertas",))["Alertas"][-1]["resolvido"] == "sim"


def test_conversa_salva_e_carrega(planilha):
    historico = [{"role": "model", "texto": "Olá", "quando": "02/12/2026 10:00"}]
    linha = planilha.salvar_conversa(None, "ANA-001", "aguardando", historico, "Happy: Olá")
    conversa = planilha.carregar_conversa("ana-001")
    assert conversa["linha"] == linha and conversa["historico"] == historico and conversa["atendimento"] == "happy"
    planilha.definir_atendimento(linha, "humano")
    planilha.salvar_conversa(linha, "ANA-001", "aguardando", historico, "Happy: Olá")  # não mexe no atendimento
    assert planilha.carregar_conversa("ANA-001")["atendimento"] == "humano"


def test_reiniciar_demonstracao(planilha):
    planilha.reservar_horario("ANA-001", dia_futuro(10), "10:00")
    planilha.salvar_resumo("ANA-001", {})
    planilha.salvar_conversa(None, "ANA-001", "agendado", [], "")
    planilha.reiniciar_demonstracao()
    dados = planilha.ler_tudo()
    assert all(c["status"] == STATUS_INICIAL for c in dados["Candidatos"])
    assert all(h["status"] == "livre" and not h["codigo_candidato"] for h in dados["Agenda"])
    assert not dados["Resumos"] and not dados["Alertas"] and not dados["Conversas"]
