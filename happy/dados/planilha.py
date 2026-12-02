"""A classe Planilha: junta todas as partes do módulo dados numa coisa só.

    Planilha = Conexao + Candidatos + Agenda + Resumos + Conversas

Assim, quem usa só precisa de um objeto: planilha.buscar_candidato(...),
planilha.reservar_horario(...), planilha.salvar_resumo(...) etc. Cada função
continua morando no arquivo da sua aba.
"""

from happy.dados.agenda import Agenda
from happy.dados.candidatos import Candidatos
from happy.dados.conexao import Conexao
from happy.dados.conversas import Conversas
from happy.dados.resumos import Resumos
from happy.status import STATUS_INICIAL


class Planilha(Candidatos, Agenda, Resumos, Conversas, Conexao):
    """Leitura e gravação em todas as abas da planilha."""

    def reiniciar_demonstracao(self) -> None:
        """Volta ao estado inicial: candidatos aguardando, agenda livre, sem resumos, alertas e conversas.

        Os horários cadastrados e os candidatos continuam; só o andamento é apagado.
        """
        ultima = max((c["_linha"] for c in self._linhas("Candidatos")), default=1)
        if ultima > 1:
            self._gravar("Candidatos", f"E2:E{ultima}", [[STATUS_INICIAL]] * (ultima - 1))
        ultima = max((h["_linha"] for h in self._linhas("Agenda")), default=1)
        if ultima > 1:
            self._gravar("Agenda", f"E2:F{ultima}", [["livre", ""]] * (ultima - 1))
        for nome in ("Resumos", "Alertas", "Conversas"):
            aba = self._aba(nome)
            self._executar(lambda: aba.batch_clear(["A2:Z5000"]))
