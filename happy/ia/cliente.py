"""A classe Happy: conversa com o Gemini.

O histórico da conversa vai inteiro para o Gemini a cada mensagem: é assim que a
Happy "lembra" o que já foi dito. Se o modelo principal estiver sobrecarregado,
ela tenta os modelos reserva, nesta ordem, e depois espera e tenta de novo.
"""

import json
import time

from happy.ia.prompts import instrucoes_do_resumo, modelo_do_resumo
from happy.ia.texto import texto_para_ia, transcrever

MODELO_PADRAO = "gemini-3.8-flash"
# Usados, nesta ordem, quando o modelo principal está sobrecarregado ou sem cota.
MODELOS_RESERVA = ["gemini-3.7-flash", "gemini-3.5-flash-lite"]
# Se todos estiverem sobrecarregados, espera um pouco e tenta a lista de novo.
RODADAS = 2
ESPERA_ENTRE_RODADAS = 3  # segundos
# Erros em que vale tentar o modelo reserva: limite atingido (429) e instabilidade do Google (5xx).
CODIGOS_PARA_RESERVA = {429, 500, 502, 503, 504}

# Mensagem fixa mostrada quando o Gemini não responde (teste 12 do plano).
MENSAGEM_INSTABILIDADE = (
    "Desculpe, estou com uma instabilidade agora e não consegui responder. "
    "Sua conversa não foi perdida: tente enviar a mensagem de novo em alguns instantes."
)


class HappyIndisponivel(Exception):
    """O Gemini não respondeu (fora do ar, chave errada, limite atingido...)."""


class Happy:
    """Conversa com o Gemini usando as instruções da Happy."""

    def __init__(self, api_key: str, modelo: str = MODELO_PADRAO, modelos_reserva=None):
        # Import aqui dentro para o resto do projeto funcionar (e ser testado) sem a biblioteca.
        from google import genai

        self._cliente = genai.Client(api_key=api_key)
        reservas = MODELOS_RESERVA if modelos_reserva is None else modelos_reserva
        self._modelos = [modelo] + [m for m in reservas if m and m != modelo]
        self.ultimo_modelo = None  # qual modelo respondeu por último (aparece no menu lateral)

    def responder(self, instrucoes: str, historico: list, ferramentas: list = None) -> str:
        """Gera a próxima mensagem da Happy.

        historico: lista de mensagens {"role": "user" ou "model", "texto": "..."}.
        ferramentas: funções Python que a IA pode chamar (function calling), como as de agenda.
            A biblioteca do Gemini executa a função pedida e devolve o resultado para a IA
            antes de ela escrever a resposta final.
        """
        from google.genai import types

        # Mensagens seguidas do mesmo lado (ex.: conversa retomada) viram uma só, como o Gemini espera.
        conteudos = []
        for mensagem in historico:
            parte = types.Part(text=texto_para_ia(mensagem))
            if conteudos and conteudos[-1].role == mensagem["role"]:
                conteudos[-1].parts.append(parte)
            else:
                conteudos.append(types.Content(role=mensagem["role"], parts=[parte]))
        # O Gemini 3.8 Flash não aceita temperature/top_p/top_k: só as instruções (e as ferramentas).
        if ferramentas:
            config = types.GenerateContentConfig(system_instruction=instrucoes, tools=list(ferramentas))
        else:
            config = types.GenerateContentConfig(system_instruction=instrucoes)
        return self._gerar(conteudos, config)

    def gerar_resumo(self, historico: list, nome: str) -> dict:
        """Lê a conversa e devolve o resumo da pré-entrevista no formato fixo (dicionário)."""
        from google.genai import types

        config = types.GenerateContentConfig(
            system_instruction=instrucoes_do_resumo(),
            response_mime_type="application/json",
            response_schema=modelo_do_resumo(),
        )
        transcricao = transcrever(historico, nome)
        conteudos = [types.Content(role="user", parts=[types.Part(text=f"Transcrição da conversa:\n{transcricao}")])]
        texto = self._gerar(conteudos, config)
        try:
            return json.loads(texto)
        except ValueError as erro:
            raise HappyIndisponivel(f"Resumo em formato inválido: {texto[:200]}") from erro

    # -------------------------------------------------------------- tentativas e reservas
    def _gerar(self, conteudos, config) -> str:
        falhas = []
        texto = ""
        for rodada in range(RODADAS):
            if rodada:
                time.sleep(ESPERA_ENTRE_RODADAS)
            texto, so_sobrecarga = self._tentar_modelos(conteudos, config, falhas)
            if texto or not so_sobrecarga:
                break
        if texto:
            return texto
        raise HappyIndisponivel(" | ".join(falhas))

    def _tentar_modelos(self, conteudos, config, falhas):
        """Tenta cada modelo da lista. Devolve (texto, todas_as_falhas_foram_sobrecarga)."""
        for modelo in self._modelos:
            try:
                resposta = self._cliente.models.generate_content(model=modelo, contents=conteudos, config=config)
                texto = (getattr(resposta, "text", None) or "").strip()
            except Exception as erro:
                codigo = getattr(erro, "code", None)
                falhas.append(f"{modelo}: {codigo or ''} {erro}".strip())
                if codigo in CODIGOS_PARA_RESERVA:
                    continue  # tenta o próximo modelo
                return "", False  # erro que outro modelo não resolve (ex.: chave inválida)
            if texto:
                self.ultimo_modelo = modelo
                return texto, True
            falhas.append(f"{modelo}: resposta vazia")
        return "", True


class HappyForaDoAr:
    """Simula o Gemini fora do ar, para o teste 12 (ligada no "modo de teste" do chat).

    Toda chamada falha como se o Google não respondesse, sem mexer na chave real.
    """

    ultimo_modelo = None

    def responder(self, *args, **kwargs):
        raise HappyIndisponivel("Simulação de teste: Gemini fora do ar")

    def gerar_resumo(self, *args, **kwargs):
        raise HappyIndisponivel("Simulação de teste: Gemini fora do ar")
