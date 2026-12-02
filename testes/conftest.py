"""Peças comuns a todos os testes: uma planilha de mentira e uma Happy de mentira.

Assim os testes rodam sem internet, sem a chave do Gemini e sem mexer na planilha real.
"""

import re
from datetime import datetime, timedelta

import pytest

from happy.dados import Planilha
from happy.datas import FUSO

# ---------------------------------------------------------------- planilha de mentira


class AbaFalsa:
    """Imita uma aba do Google Sheets (só o que o projeto usa)."""

    def __init__(self, titulo, linhas):
        self.title = titulo
        self.linhas = [list(linha) for linha in linhas]

    def get_all_values(self):
        return [list(linha) for linha in self.linhas]

    def row_values(self, numero):
        return list(self.linhas[numero - 1]) if numero <= len(self.linhas) else []

    def _por(self, linha, coluna, valor):
        while len(self.linhas) < linha:
            self.linhas.append([])
        atual = self.linhas[linha - 1]
        while len(atual) < coluna:
            atual.append("")
        atual[coluna - 1] = valor

    def update_cell(self, linha, coluna, valor):
        self._por(linha, coluna, valor)

    def update(self, range_name, values, value_input_option=None):
        achado = re.match(r"([A-Z])(\d+)", range_name)
        coluna, linha = ord(achado.group(1)) - 64, int(achado.group(2))
        for i, valores in enumerate(values):
            for j, valor in enumerate(valores):
                self._por(linha + i, coluna + j, valor)

    def acell(self, endereco):
        achado = re.match(r"([A-Z])(\d+)", endereco)
        coluna, linha = ord(achado.group(1)) - 65, int(achado.group(2))
        valor = None
        if linha <= len(self.linhas) and coluna < len(self.linhas[linha - 1]):
            valor = self.linhas[linha - 1][coluna]
        return type("Celula", (), {"value": valor})()

    def append_row(self, valores, value_input_option=None):
        while self.linhas and not any(self.linhas[-1]):
            self.linhas.pop()
        self.linhas.append(list(valores))
        n = len(self.linhas)
        return {"updates": {"updatedRange": f"{self.title}!A{n}:H{n}"}}

    def batch_clear(self, intervalos):
        self.linhas = self.linhas[:1]

    def delete_rows(self, numero):
        del self.linhas[numero - 1]


class DocumentoFalso:
    def __init__(self, abas):
        self.abas = {aba.title: aba for aba in abas}

    def worksheets(self):
        return list(self.abas.values())

    def worksheet(self, nome):
        return self.abas[nome]

    def add_worksheet(self, title, rows, cols):
        self.abas[title] = AbaFalsa(title, [[]])
        return self.abas[title]

    def values_batch_get(self, nomes):
        return {"valueRanges": [{"values": self.abas[n].get_all_values()} for n in nomes]}


def dia_futuro(dias: int) -> str:
    """Uma data daqui a N dias, no formato da planilha (os testes não "vencem" com o tempo)."""
    return (datetime.now(FUSO) + timedelta(days=dias)).strftime("%d/%m/%Y")


LOJA = "Shopping Anália Franco"


@pytest.fixture
def planilha():
    """Uma Planilha de verdade (o código do projeto), ligada a um documento de mentira."""
    documento = DocumentoFalso([
        AbaFalsa("Candidatos", [
            ["codigo", "nome", "vaga", "loja", "status"],
            ["ANA-001", "Ana Souza", "Assistente de Loja", LOJA, "aguardando decisao do recrutador"],
            ["MAR-002", "Marina Alves", "Assistente de Loja", LOJA, "aguardando pre-entrevista"],
            ["PED-003", "Pedro Costa", "Assistente de Loja", LOJA, "aguardando pre-entrevista"],
        ]),
        AbaFalsa("Agenda", [
            ["data", "horario", "gerente", "loja", "status", "codigo_candidato"],
            [dia_futuro(10), "10:00", "Gerente da loja", LOJA, "livre", ""],
            [dia_futuro(10), "15:00", "Gerente da loja", LOJA, "livre", ""],
            [dia_futuro(11), "10:00", "Gerente da loja", LOJA, "livre", ""],
            ["01/01/2020", "10:00", "Gerente da loja", LOJA, "livre", ""],  # já passou
        ]),
        AbaFalsa("Resumos", [[
            "codigo", "data", "escala_6x1", "ensino_medio", "localizacao", "experiencia", "exemplo_cliente",
            "motivacao", "pretensao", "duvidas", "alertas", "decisao", "motivo_decisao",
        ]]),
        AbaFalsa("Alertas", [["data_hora", "codigo", "tipo", "descricao", "resolvido"]]),
    ])
    falsa = Planilha.__new__(Planilha)  # pula a conexão com o Google
    falsa._doc = documento
    falsa._preparar()  # cria a aba Conversas, como na planilha real
    return falsa


# ---------------------------------------------------------------- Happy de mentira


class HappyFalsa:
    """Imita a classe Happy: devolve respostas prontas e guarda o que recebeu."""

    def __init__(self, resposta="Oi! Aqui é a Happy de novo.", resumo=None):
        self.resposta = resposta
        self.resumo = resumo or {}
        self.chamadas = []
        self.ultimo_modelo = "modelo-falso"

    def responder(self, instrucoes, historico, ferramentas=None):
        self.chamadas.append({"instrucoes": instrucoes, "historico": list(historico), "ferramentas": ferramentas})
        return self.resposta

    def gerar_resumo(self, historico, nome):
        return dict(self.resumo)


@pytest.fixture
def happy_falsa():
    return HappyFalsa()


@pytest.fixture
def ana(planilha):
    return planilha.buscar_candidato("ANA-001")
