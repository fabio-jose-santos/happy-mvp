"""Aba Candidatos: quem teve o currículo aprovado (simula o Pandapé).

Colunas: codigo | nome | vaga | loja | status
"""

COLUNA_STATUS = 5  # coluna E


class Candidatos:
    def buscar_candidato(self, codigo: str):
        """Procura o candidato pelo código. Devolve um dicionário ou None."""
        codigo = (codigo or "").strip().upper()
        return next((c for c in self._linhas("Candidatos") if c.get("codigo", "").upper() == codigo), None)

    def atualizar_status_candidato(self, codigo: str, status: str) -> None:
        candidato = self.buscar_candidato(codigo)
        if candidato:
            linha = candidato["_linha"]
            self._executar(lambda: self._aba("Candidatos").update_cell(linha, COLUNA_STATUS, status))
