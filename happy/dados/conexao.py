"""A conexão com a planilha e as ferramentas que as outras partes usam.

O acesso é feito por uma conta de serviço (a "conta robô"), configurada nos secrets.
Qualquer falha do Google vira PlanilhaIndisponivel, para as telas mostrarem uma
mensagem amigável em vez de uma tela de erro.
"""

import re


class PlanilhaIndisponivel(Exception):
    """Não foi possível ler ou gravar na planilha."""


class PlanilhaForaDoAr:
    """Simula a planilha fora do ar, para o teste 13 (ligada no "modo de teste" do chat).

    Qualquer leitura ou gravação falha com PlanilhaIndisponivel, sem mexer na planilha real.
    """

    def __getattr__(self, nome):
        def falhar(*args, **kwargs):
            raise PlanilhaIndisponivel("Simulação de teste: planilha fora do ar")

        return falhar


def numero_da_linha(resposta) -> int:
    """Descobre em que linha o append_row gravou (ex.: 'Conversas!A7:F7' -> 7)."""
    intervalo = ((resposta or {}).get("updates") or {}).get("updatedRange", "")
    achado = re.search(r"![A-Z]+(\d+)", intervalo)
    return int(achado.group(1)) if achado else 0


def para_dicionarios(valores: list) -> list:
    """Transforma as linhas da planilha (1ª linha = cabeçalho) em dicionários de texto.

    Cada dicionário ganha "_linha": o número da linha na planilha (útil para gravar depois).
    """
    if not valores:
        return []
    cabecalho = [str(c).strip() for c in valores[0]]
    linhas = []
    for numero, linha in enumerate(valores[1:], start=2):
        if not any(str(v).strip() for v in linha):
            continue
        item = {c: (str(linha[i]).strip() if i < len(linha) else "") for i, c in enumerate(cabecalho) if c}
        item["_linha"] = numero
        linhas.append(item)
    return linhas


class Conexao:
    """Base da Planilha: abre o arquivo e oferece leitura e gravação seguras."""

    def __init__(self, credenciais: dict, planilha_id: str):
        try:
            import gspread

            cliente = gspread.service_account_from_dict(credenciais)
            self._doc = cliente.open_by_key(planilha_id)
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro
        self._preparar()

    def _preparar(self) -> None:
        """Chamado ao conectar: as partes que precisam de algo pronto (ex.: uma aba) fazem aqui."""

    def _garantir_aba(self, nome: str, cabecalho: list) -> None:
        """Cria a aba com o cabeçalho se ela não existir, ou completa o cabeçalho se faltar coluna."""
        try:
            nomes = [aba.title for aba in self._doc.worksheets()]
            if nome not in nomes:
                aba = self._doc.add_worksheet(title=nome, rows=200, cols=len(cabecalho))
                aba.update(range_name="A1", values=[cabecalho])
            else:
                aba = self._doc.worksheet(nome)
                if aba.row_values(1) != cabecalho:
                    aba.update(range_name="A1", values=[cabecalho])
        except Exception as erro:
            raise PlanilhaIndisponivel(f"Aba '{nome}': {type(erro).__name__}: {erro}") from erro

    def _aba(self, nome: str):
        try:
            return self._doc.worksheet(nome)
        except Exception as erro:
            raise PlanilhaIndisponivel(f"Aba '{nome}': {type(erro).__name__}: {erro}") from erro

    def _executar(self, funcao, *args):
        """Roda uma chamada ao Google e transforma qualquer falha em PlanilhaIndisponivel."""
        try:
            return funcao(*args)
        except PlanilhaIndisponivel:
            raise
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro

    def _linhas(self, aba: str) -> list:
        """Todas as linhas de uma aba, como dicionários."""
        return para_dicionarios(self._executar(lambda: self._aba(aba).get_all_values()))

    def _acrescentar(self, aba: str, linha: list):
        # RAW: grava o texto como está (sem o Sheets transformar "3 mil" ou datas em outra coisa).
        return self._executar(lambda: self._aba(aba).append_row(linha, value_input_option="RAW"))

    def _gravar(self, aba: str, intervalo: str, valores: list) -> None:
        """Grava valores num intervalo (ex.: "E5:F5", [["reservado", "ANA-001"]])."""
        self._executar(lambda: self._aba(aba).update(range_name=intervalo, values=valores, value_input_option="RAW"))

    def ler_tudo(self, abas=("Candidatos", "Agenda", "Resumos", "Alertas", "Conversas")) -> dict:
        """Lê várias abas de uma vez só (uma chamada ao Google) e devolve listas de dicionários."""
        abas = list(abas)
        resposta = self._executar(lambda: self._doc.values_batch_get(abas))
        return {nome: para_dicionarios(intervalo.get("values", []))
                for nome, intervalo in zip(abas, resposta.get("valueRanges", []))}
