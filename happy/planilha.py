"""Leitura e gravação na planilha do Google Sheets.

A planilha faz o papel dos sistemas da Ri Happy no MVP:
- aba Candidatos: quem teve o currículo aprovado (simula o Pandapé)
- aba Agenda: horários livres do gerente (usada na Fase 3)
- aba Resumos: o resumo de cada pré-entrevista, para o recrutador decidir
- aba Alertas: casos que precisam de uma pessoa

O acesso é feito por uma conta de serviço (a "conta robô"), configurada nos secrets.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")

COLUNAS_RESUMO = [
    "codigo", "data", "escala_6x1", "ensino_medio", "localizacao", "experiencia",
    "exemplo_cliente", "motivacao", "pretensao", "duvidas", "alertas", "decisao", "motivo_decisao",
]


class PlanilhaIndisponivel(Exception):
    """Não foi possível ler ou gravar na planilha."""


def agora() -> str:
    return datetime.now(FUSO).strftime("%d/%m/%Y %H:%M")


class Planilha:
    def __init__(self, credenciais: dict, planilha_id: str):
        try:
            import gspread

            cliente = gspread.service_account_from_dict(credenciais)
            self._doc = cliente.open_by_key(planilha_id)
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro

    def _aba(self, nome: str):
        try:
            return self._doc.worksheet(nome)
        except Exception as erro:
            raise PlanilhaIndisponivel(f"Aba '{nome}': {type(erro).__name__}: {erro}") from erro

    # ------------------------------------------------------------ candidatos
    def buscar_candidato(self, codigo: str):
        """Procura o candidato pelo código na aba Candidatos. Devolve um dict ou None."""
        codigo = (codigo or "").strip().upper()
        try:
            for linha in self._aba("Candidatos").get_all_records():
                if str(linha.get("codigo", "")).strip().upper() == codigo:
                    return {chave: str(valor) for chave, valor in linha.items()}
        except PlanilhaIndisponivel:
            raise
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro
        return None

    def atualizar_status_candidato(self, codigo: str, status: str) -> None:
        try:
            aba = self._aba("Candidatos")
            codigos = [c.strip().upper() for c in aba.col_values(1)]
            if codigo.upper() in codigos:
                aba.update_cell(codigos.index(codigo.upper()) + 1, 5, status)  # coluna E = status
        except PlanilhaIndisponivel:
            raise
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro

    # ------------------------------------------------------------ resumos e alertas
    def salvar_resumo(self, codigo: str, resumo: dict) -> None:
        """Grava uma linha na aba Resumos. A decisão começa como 'pendente'."""
        valores = dict(resumo)
        valores.update({"codigo": codigo, "data": agora()})
        valores.setdefault("decisao", "pendente")
        valores.setdefault("motivo_decisao", "")
        linha = [str(valores.get(coluna, "")) for coluna in COLUNAS_RESUMO]
        self._acrescentar("Resumos", linha)

    def registrar_alerta(self, codigo: str, tipo: str, descricao: str) -> None:
        self._acrescentar("Alertas", [agora(), codigo, tipo, descricao, "não"])

    def _acrescentar(self, aba: str, linha: list) -> None:
        try:
            # RAW: grava o texto como está (sem o Sheets transformar "3 mil" ou datas em outra coisa).
            self._aba(aba).append_row(linha, value_input_option="RAW")
        except PlanilhaIndisponivel:
            raise
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro
