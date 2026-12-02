"""Aba Conversas: uma conversa por candidato, como no WhatsApp.

Colunas: inicio | codigo | etapa | atualizado_em | mensagens | transcricao | historico_json | atendimento

- transcricao: o texto da conversa, para ler na planilha;
- historico_json: as mensagens com detalhes, para a Happy continuar de onde parou;
- atendimento: "happy" (a IA responde) ou "humano" (a recrutadora assumiu e a Happy fica em pausa).
"""

import json

from happy.dados.conexao import numero_da_linha
from happy.datas import agora

COLUNAS_CONVERSA = ["inicio", "codigo", "etapa", "atualizado_em", "mensagens", "transcricao", "historico_json",
                    "atendimento"]
COLUNA_ETAPA = 3        # C
COLUNA_ATENDIMENTO = 8  # H
LIMITE_DE_TEXTO = 45000  # uma célula do Google Sheets aceita até 50 mil caracteres


class Conversas:
    def _preparar(self) -> None:
        super()._preparar()
        self._garantir_aba("Conversas", COLUNAS_CONVERSA)  # cria a aba se ela ainda não existir

    def carregar_conversa(self, codigo: str, linhas: list = None):
        """A conversa do candidato: {"linha", "etapa", "historico", "atendimento"} ou None.

        linhas: as linhas da aba Conversas, se já foram lidas (evita ler de novo).
        """
        codigo = codigo.strip().upper()
        linhas = self._linhas("Conversas") if linhas is None else linhas
        conversas = [c for c in linhas if c.get("codigo", "").upper() == codigo]
        if not conversas:
            return None
        conversa = conversas[-1]
        try:
            historico = json.loads(conversa.get("historico_json") or "[]")
        except ValueError:
            historico = []
        return {
            "linha": conversa["_linha"],
            "etapa": conversa.get("etapa", ""),
            "historico": historico,
            "atendimento": "humano" if conversa.get("atendimento", "").lower() == "humano" else "happy",
        }

    def salvar_conversa(self, linha, codigo: str, etapa: str, historico: list, transcricao: str) -> int:
        """Grava a conversa e devolve a linha. linha=None cria uma conversa nova.

        A coluna "atendimento" não é mexida aqui (ver definir_atendimento).
        """
        codigo = codigo.strip().upper()
        inicio = next((m.get("quando") for m in historico if m.get("quando")), agora())
        mensagens = str(sum(1 for m in historico if not m.get("oculta")))
        valores = [inicio, codigo, etapa, agora(), mensagens, transcricao[:LIMITE_DE_TEXTO],
                   json.dumps(historico, ensure_ascii=False)[:LIMITE_DE_TEXTO]]
        if not linha:
            return numero_da_linha(self._acrescentar("Conversas", valores + ["happy"]))
        self._gravar("Conversas", f"A{linha}:G{linha}", [valores])
        return linha

    def definir_atendimento(self, linha: int, modo: str, etapa: str = None) -> None:
        """Quem responde o candidato: "happy" ou "humano". Pode atualizar a etapa junto."""
        aba = self._aba("Conversas")
        self._executar(lambda: aba.update_cell(linha, COLUNA_ATENDIMENTO, modo))
        if etapa:
            self._executar(lambda: aba.update_cell(linha, COLUNA_ETAPA, etapa))
