"""As ferramentas que a Happy pode chamar (function calling).

A IA decide QUANDO chamar; quem lê e grava na planilha é este código. Por isso a
Happy nunca inventa horários nem reserva um horário ocupado.

    aguardando e retorno -> registrar_pedido_ao_recrutador
    agendamento          -> listar_horarios_livres, reservar_horario, registrar_pedido_ao_recrutador
    agendado             -> listar_horarios_livres, remarcar_horario, registrar_pedido_ao_recrutador

O texto que explica as ferramentas para a IA fica em happy/ia/prompts.py
(FERRAMENTAS_POR_ETAPA). Um teste confere se as duas listas batem.
"""

from dataclasses import dataclass, field

TIPOS_DE_PEDIDO = ("remarcar", "desistencia", "sem_horario", "contestacao", "pedido_de_pessoa",
                   "duvida_sem_resposta", "caso_sensivel", "dados_pessoais")
ERRO_DA_AGENDA = {"ok": False, "motivo": "a agenda está indisponível agora; peça para tentar em instantes"}


@dataclass
class EstadoDasFerramentas:
    """O que as ferramentas fizeram. O chat guarda este estado entre uma mensagem e outra."""

    reserva: dict = None              # o horário reservado ou remarcado agora
    mudou_para_agendado: bool = False  # depois de reservar, a conversa passa para a etapa "agendado"
    pedidos_registrados: set = field(default_factory=set)  # evita registrar o mesmo pedido duas vezes


def criar_ferramentas(planilha, codigo: str, etapa: str, estado: EstadoDasFerramentas, ao_falhar=None):
    """As funções que a Happy pode usar nesta etapa (ou None, na pré-entrevista).

    ao_falhar(erro, onde): opcional, para o chat registrar o erro técnico.
    """
    if not planilha or etapa == "pre_entrevista":
        return None

    def falhou(erro, onde):
        if ao_falhar:
            ao_falhar(erro, onde)

    def registrar_pedido_ao_recrutador(tipo: str, descricao: str) -> dict:
        """Registra um pedido do candidato para o recrutador ver no painel.

        Args:
            tipo: um destes: remarcar, desistencia, sem_horario, contestacao, pedido_de_pessoa,
                duvida_sem_resposta, caso_sensivel, dados_pessoais.
            descricao: uma frase curta com o pedido, sem dados sensíveis.
        """
        tipo = tipo if tipo in TIPOS_DE_PEDIDO else "pedido_de_pessoa"
        if (tipo, descricao) in estado.pedidos_registrados:
            return {"ok": True, "observacao": "este pedido já tinha sido registrado"}
        try:
            planilha.registrar_alerta(codigo, tipo, descricao)
        except Exception as erro:
            falhou(erro, "Planilha (pedido ao recrutador)")
            return {"ok": False, "motivo": "não foi possível registrar agora; diga que o recrutador será avisado"}
        estado.pedidos_registrados.add((tipo, descricao))
        return {"ok": True}

    def listar_horarios_livres() -> dict:
        """Lista os horários livres para a entrevista presencial com o gerente da loja."""
        try:
            horarios = [
                {"dia_da_semana": h.get("dia_da_semana", ""), "data": h.get("data", ""),
                 "horario": h.get("horario", ""), "loja": h.get("loja", "")}
                for h in planilha.horarios_livres()
            ]
        except Exception as erro:
            falhou(erro, "Agenda (listar)")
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
            falhou(erro, "Agenda (reservar)")
            return ERRO_DA_AGENDA
        if resultado.get("ok"):
            estado.reserva = resultado
            estado.mudou_para_agendado = True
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
            falhou(erro, "Agenda (remarcar)")
            return ERRO_DA_AGENDA
        if resultado.get("ok"):
            estado.reserva = resultado
            estado.mudou_para_agendado = True
            if resultado.get("anterior"):
                try:  # aviso informativo para o recrutador e o gerente
                    planilha.registrar_alerta(
                        codigo, "remarcou",
                        f"Remarcou de {resultado['anterior']} para {resultado['data']} às {resultado['horario']}",
                    )
                except Exception as erro:
                    falhou(erro, "Planilha (aviso de remarcação)")
        return resultado

    if etapa == "agendamento":
        return [listar_horarios_livres, reservar_horario, registrar_pedido_ao_recrutador]
    if etapa == "agendado":
        return [listar_horarios_livres, remarcar_horario, registrar_pedido_ao_recrutador]
    return [registrar_pedido_ao_recrutador]
