"""Aba Agenda: os horários de entrevista do gerente.

Colunas: data | horario | gerente | loja | status ("livre" ou "reservado") | codigo_candidato

As funções de reserva devolvem {"ok": True, ...} ou {"ok": False, "motivo": ...}:
a Happy lê esse resultado e só confirma ao candidato quando ok = true.
"""

from happy.datas import NUNCA, dia_da_semana, ja_passou, quando
from happy.status import AGENDADA, CONVIDADO

OCUPADO = {"ok": False, "motivo": "esse horário acabou de ser reservado por outra pessoa"}


def _descrever(h: dict, **extras) -> dict:
    return {"ok": True, "data": h["data"], "horario": h["horario"], "dia_da_semana": dia_da_semana(h),
            "loja": h.get("loja", ""), **extras}


class Agenda:
    # ------------------------------------------------------------ leitura
    def horarios_livres(self) -> list:
        """Horários livres que ainda não passaram, do mais próximo para o mais distante."""
        livres = [
            {"data": h["data"], "horario": h["horario"], "dia_da_semana": dia_da_semana(h),
             "gerente": h.get("gerente", ""), "loja": h.get("loja", "")}
            for h in self._linhas("Agenda")
            if h.get("status", "").lower() == "livre" and not ja_passou(h)
        ]
        return sorted(livres, key=lambda h: quando(h) or NUNCA)

    def horario_do_candidato(self, codigo: str):
        """O horário reservado para o candidato (ou None)."""
        codigo = codigo.strip().upper()
        return next((h for h in self._linhas("Agenda")
                     if h.get("codigo_candidato", "").upper() == codigo and h.get("status", "").lower() == "reservado"),
                    None)

    def _procurar(self, data: str, horario: str):
        return next((h for h in self._linhas("Agenda")
                     if h.get("data", "").strip() == data.strip() and h.get("horario", "").strip() == horario.strip()),
                    None)

    def _problema_para_reservar(self, alvo):
        """Por que esse horário não pode ser reservado (ou None se pode)."""
        if not alvo:
            return {"ok": False, "motivo": "esse horário não existe na agenda"}
        if ja_passou(alvo):
            return {"ok": False, "motivo": "esse horário já passou"}
        if alvo.get("status", "").lower() != "livre":
            return OCUPADO
        return None

    def _ocupar(self, linha: int, codigo: str) -> bool:
        """Marca o horário como reservado e confere se ficou mesmo com este candidato."""
        self._gravar("Agenda", f"E{linha}:F{linha}", [["reservado", codigo]])
        dono = self._executar(lambda: self._aba("Agenda").acell(f"F{linha}").value)
        return str(dono or "").strip().upper() == codigo

    def _liberar(self, linha: int) -> None:
        self._gravar("Agenda", f"E{linha}:F{linha}", [["livre", ""]])

    # ------------------------------------------------------------ usadas pela Happy
    def reservar_horario(self, codigo: str, data: str, horario: str) -> dict:
        """Reserva o horário para o candidato.

        Antes de gravar, lê a agenda de novo; depois, confere a gravação. Se outro candidato
        pegou o horário nesse meio-tempo, a reserva é recusada (teste 14).
        """
        codigo = codigo.strip().upper()
        ja_tem = self.horario_do_candidato(codigo)
        if ja_tem:
            return _descrever(ja_tem, observacao="o candidato já tinha este horário reservado")
        alvo = self._procurar(data, horario)
        problema = self._problema_para_reservar(alvo)
        if problema:
            return problema
        if not self._ocupar(alvo["_linha"], codigo):
            return OCUPADO
        self.atualizar_status_candidato(codigo, AGENDADA)
        return _descrever(alvo)

    def remarcar_horario(self, codigo: str, data: str, horario: str) -> dict:
        """Troca a entrevista do candidato para outro horário livre e libera o anterior."""
        codigo = codigo.strip().upper()
        atual = self.horario_do_candidato(codigo)
        if not atual:
            return self.reservar_horario(codigo, data, horario)
        if atual["data"].strip() == data.strip() and atual["horario"].strip() == horario.strip():
            return _descrever(atual, observacao="esse já é o horário agendado")
        alvo = self._procurar(data, horario)
        problema = self._problema_para_reservar(alvo)
        if problema:
            return problema
        # Primeiro garante o horário novo; só depois libera o antigo (o candidato nunca fica sem horário).
        if not self._ocupar(alvo["_linha"], codigo):
            return OCUPADO
        self._liberar(atual["_linha"])
        return _descrever(alvo, anterior=f"{atual['data']} às {atual['horario']}")

    # ------------------------------------------------------------ usadas pelo painel
    def cancelar_reserva(self, codigo: str) -> None:
        """Libera o horário do candidato e o devolve para a etapa de escolher horário."""
        atual = self.horario_do_candidato(codigo)
        if atual:
            self._liberar(atual["_linha"])
        self.atualizar_status_candidato(codigo, CONVIDADO)

    def adicionar_horario(self, data: str, horario: str, gerente: str, loja: str) -> None:
        """Acrescenta um horário livre na agenda."""
        if self._procurar(data, horario):
            raise ValueError(f"O horário {data} às {horario} já existe na agenda.")
        self._acrescentar("Agenda", [data, horario, gerente, loja, "livre", ""])

    def remover_horario(self, data: str, horario: str) -> None:
        """Remove um horário da agenda. Só horários livres podem ser removidos."""
        alvo = self._procurar(data, horario)
        if not alvo:
            raise ValueError("Horário não encontrado na agenda.")
        if alvo.get("status", "").lower() != "livre":
            raise ValueError("Esse horário já foi reservado. Cancele o agendamento antes de remover.")
        self._executar(lambda: self._aba("Agenda").delete_rows(alvo["_linha"]))
