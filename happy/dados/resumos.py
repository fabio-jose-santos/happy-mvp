"""Abas Resumos e Alertas.

Resumos: codigo | data | escala_6x1 | ensino_medio | localizacao | experiencia | exemplo_cliente |
         motivacao | pretensao | duvidas | alertas | decisao | motivo_decisao
Alertas: data_hora | codigo | tipo | descricao | resolvido
"""

from happy.dados.conexao import PlanilhaIndisponivel
from happy.datas import agora

COLUNAS_RESUMO = [
    "codigo", "data", "escala_6x1", "ensino_medio", "localizacao", "experiencia",
    "exemplo_cliente", "motivacao", "pretensao", "duvidas", "alertas", "decisao", "motivo_decisao",
]
COLUNA_RESOLVIDO = 5  # coluna E da aba Alertas


class Resumos:
    # ------------------------------------------------------------ resumos e decisão
    def salvar_resumo(self, codigo: str, resumo: dict) -> None:
        """Grava uma linha na aba Resumos. A decisão começa como "pendente"."""
        valores = dict(resumo)
        valores.update({"codigo": codigo, "data": agora()})
        valores.setdefault("decisao", "pendente")
        valores.setdefault("motivo_decisao", "")
        self._acrescentar("Resumos", [str(valores.get(coluna, "")) for coluna in COLUNAS_RESUMO])

    def resumo_do_candidato(self, codigo: str):
        """O resumo mais recente do candidato (ou None)."""
        codigo = codigo.strip().upper()
        resumos = [r for r in self._linhas("Resumos") if r.get("codigo", "").upper() == codigo]
        return resumos[-1] if resumos else None

    def registrar_decisao(self, codigo: str, decisao: str, motivo: str = "") -> None:
        """Grava a decisão do recrutador (colunas L e M) no resumo mais recente do candidato."""
        resumo = self.resumo_do_candidato(codigo)
        if not resumo:
            raise PlanilhaIndisponivel(f"Nenhum resumo encontrado para {codigo}")
        linha = resumo["_linha"]
        self._gravar("Resumos", f"L{linha}:M{linha}", [[decisao, motivo]])

    # ------------------------------------------------------------ alertas
    def registrar_alerta(self, codigo: str, tipo: str, descricao: str) -> None:
        self._acrescentar("Alertas", [agora(), codigo, tipo, descricao, "não"])

    def resolver_alerta(self, linha: int) -> None:
        """Marca o alerta como resolvido quando o recrutador já cuidou dele."""
        self._executar(lambda: self._aba("Alertas").update_cell(linha, COLUNA_RESOLVIDO, "sim"))
