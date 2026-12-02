"""A Happy: monta as instruções e conversa com o Gemini.

Fluxo simples:
1. As instruções (system prompt) vêm de prompts/system_prompt.md.
2. A FAQ e os dados da vaga vêm da pasta conhecimento/ e entram no prompt.
3. O histórico da conversa vai inteiro para o Gemini a cada mensagem
   (é assim que a Happy "lembra" o que já foi respondido).
"""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
MODELO_PADRAO = "gemini-3.8-flash"
# Usado quando o modelo principal está sobrecarregado ou sem cota.
MODELO_RESERVA = "gemini-3.7-flash"
# Erros em que vale tentar o modelo reserva: limite atingido (429) e instabilidade do Google (5xx).
CODIGOS_PARA_RESERVA = {429, 500, 502, 503, 504}

# Mensagem fixa mostrada quando o Gemini não responde (teste 12 do plano).
MENSAGEM_INSTABILIDADE = (
    "Desculpe, estou com uma instabilidade agora e não consegui responder. "
    "Sua conversa não foi perdida: tente enviar a mensagem de novo em alguns instantes."
)


class HappyIndisponivel(Exception):
    """O Gemini não respondeu (fora do ar, chave errada, limite atingido...)."""


def _ler(caminho_relativo: str) -> str:
    return (RAIZ / caminho_relativo).read_text(encoding="utf-8")


def carregar_vaga() -> dict:
    return json.loads(_ler("conhecimento/vaga.json"))


def carregar_candidatos() -> list:
    return json.loads(_ler("conhecimento/candidatos.json"))


def buscar_candidato(codigo: str):
    """Devolve o candidato pelo código (ex.: ANA-001) ou None se não existir."""
    codigo = (codigo or "").strip().upper()
    for candidato in carregar_candidatos():
        if candidato["codigo"] == codigo:
            return candidato
    return None


def montar_instrucoes(candidato: dict) -> str:
    """Junta o system prompt com os dados do candidato, da vaga e a FAQ."""
    vaga = carregar_vaga()
    dados = "\n".join([
        f"- Candidato(a): {candidato['nome']}",
        f"- Vaga: {vaga['vaga']}",
        f"- Loja: {vaga['loja']} (na abertura, use: {vaga['loja_curta']})",
        f"- Contrato: {vaga['contrato']}",
        f"- Escala: {vaga['escala']}",
        f"- Requisitos: {' e '.join(vaga['requisitos'])}",
    ])
    prompt = _ler("prompts/system_prompt.md")
    return prompt.replace("{{DADOS_DA_CONVERSA}}", dados).replace("{{FAQ}}", _ler("conhecimento/faq.md").strip())


def limpar_mensagem_do_candidato(texto: str) -> str:
    """Impede que o candidato se passe pelo sistema.

    Comandos como #INICIAR só podem vir do próprio app. Se o candidato
    digitar algo começando com #, o # é removido antes de ir para a IA.
    """
    return (texto or "").strip().lstrip("#").strip()


class Happy:
    """Conversa com o Gemini usando as instruções da Happy."""

    def __init__(self, api_key: str, modelo: str = MODELO_PADRAO, modelo_reserva: str = MODELO_RESERVA):
        # Import aqui dentro para que o resto do arquivo funcione mesmo sem a biblioteca (útil em testes).
        from google import genai

        self._cliente = genai.Client(api_key=api_key)
        self._modelos = [modelo] + ([modelo_reserva] if modelo_reserva and modelo_reserva != modelo else [])
        self.ultimo_modelo = None  # qual modelo respondeu por último (aparece no menu lateral)

    def responder(self, instrucoes: str, historico: list) -> str:
        """Gera a próxima mensagem da Happy.

        historico: lista de mensagens no formato {"role": "user" ou "model", "texto": "..."}.
        """
        from google.genai import types

        conteudos = [
            types.Content(role=m["role"], parts=[types.Part(text=m["texto"])])
            for m in historico
        ]
        falhas = []
        for modelo in self._modelos:
            try:
                resposta = self._cliente.models.generate_content(
                    model=modelo,
                    contents=conteudos,
                    # O Gemini 3.8 Flash não aceita temperature/top_p/top_k: só as instruções.
                    config=types.GenerateContentConfig(system_instruction=instrucoes),
                )
                texto = (getattr(resposta, "text", None) or "").strip()
            except Exception as erro:
                codigo = getattr(erro, "code", None)
                falhas.append(f"{modelo}: {codigo or ''} {erro}".strip())
                if codigo in CODIGOS_PARA_RESERVA:
                    continue  # tenta o próximo modelo
                break  # erro que outro modelo não resolve (ex.: chave inválida)
            if texto:
                self.ultimo_modelo = modelo
                return texto
            falhas.append(f"{modelo}: resposta vazia")
        raise HappyIndisponivel(" | ".join(falhas))
