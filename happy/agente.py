"""A Happy: monta as instruções e conversa com o Gemini.

Fluxo simples:
1. As instruções (system prompt) vêm de prompts/system_prompt.md.
2. A FAQ e os dados da vaga vêm da pasta conhecimento/ e entram no prompt.
3. O histórico da conversa vai inteiro para o Gemini a cada mensagem
   (é assim que a Happy "lembra" o que já foi respondido).
"""

import json
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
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


ETAPAS = ("pre_entrevista", "aguardando", "agendamento", "agendado", "retorno")

# Ferramentas que a Happy pode usar em cada etapa (o código só entrega estas; ver telas/chat.py).
_PEDIDOS = (
    "- registrar_pedido_ao_recrutador(tipo, descricao): use ANTES de dizer que vai avisar ou registrar "
    "algo para o recrutador (desistir, nenhum horário serve, contestar a decisão, falar com uma pessoa, "
    "dúvida sem resposta na FAQ, acessibilidade, pedido sobre os próprios dados, caso sensível). "
    "Descrição curta, sem dados sensíveis, um registro por pedido."
)
_LISTAR = "- listar_horarios_livres(): os horários livres do gerente, do mais próximo ao mais distante."
FERRAMENTAS_POR_ETAPA = {
    "pre_entrevista": (
        "Nenhuma. Nesta etapa você só conversa. O resumo e os alertas para o recrutador são gerados "
        "automaticamente ao final, então pode dizer que vai registrar uma informação para o recrutador."
    ),
    "aguardando": _PEDIDOS,
    "agendamento": "\n".join([
        _LISTAR,
        "- reservar_horario(data, horario): reserva o horário escolhido. Só confirme se devolver ok = true.",
        _PEDIDOS,
    ]),
    "agendado": "\n".join([
        _LISTAR,
        "- remarcar_horario(data, horario): troca a entrevista para o horário escolhido e libera o anterior. "
        "Só confirme se devolver ok = true.",
        _PEDIDOS,
    ]),
    "retorno": _PEDIDOS,
}


def montar_instrucoes(candidato: dict, etapa: str = "pre_entrevista", extras: dict = None) -> str:
    """Monta o system prompt da Happy (estrutura RACE + guardrails, em prompts/system_prompt.md).

    R (papel) e E (expectativa) e os guardrails são fixos. A (ação) vem de prompts/etapas/<etapa>.md
    e C (contexto) recebe os dados do candidato e da vaga, a FAQ e as ferramentas da etapa.

    etapa: em que ponto do processo o candidato está (ver happy/fluxo.py).
    extras: informações a mais para a etapa (ex.: horário agendado, motivo do recrutador).
    """
    if etapa not in ETAPAS:
        etapa = "pre_entrevista"
    vaga = carregar_vaga()
    linhas = [
        f"- Candidato(a): {candidato['nome']}",
        f"- Primeiro nome: {candidato['nome'].split()[0] if candidato.get('nome') else ''}",
        f"- Vaga: {vaga['vaga']}",
        f"- Loja: {vaga['loja']} (na abertura, use: {vaga['loja_curta']})",
        f"- Contrato: {vaga['contrato']}",
        f"- Escala: {vaga['escala']}",
        f"- Requisitos: {' e '.join(vaga['requisitos'])}",
    ]
    linhas += [f"- {nome}: {valor}" for nome, valor in (extras or {}).items() if valor]
    prompt = _ler("prompts/system_prompt.md")
    return (
        prompt.replace("{{DADOS_DA_CONVERSA}}", "\n".join(linhas))
        .replace("{{FAQ}}", _ler("conhecimento/faq.md").strip())
        .replace("{{ETAPA}}", _ler(f"prompts/etapas/{etapa}.md").strip())
        .replace("{{FERRAMENTAS}}", FERRAMENTAS_POR_ETAPA[etapa])
    )


def limpar_mensagem_do_candidato(texto: str) -> str:
    """Impede que o candidato se passe pelo sistema.

    Comandos como #INICIAR só podem vir do próprio app. Se o candidato
    digitar algo começando com #, o # é removido antes de ir para a IA.
    """
    return (texto or "").strip().lstrip("#").strip()


# ------------------------------------------------------------------ fim da conversa
# A Happy escreve [FIM] na última mensagem quando a pré-entrevista termina (ou quando
# o recrutador vai assumir). O app remove a marca antes de mostrar ao candidato.
MARCA_FIM = "[FIM]"
FRASES_DE_FIM = (
    "recrutador vai analisar suas respostas",
    "recrutador vai entrar em contato",
    "recrutador vai assumir",
)


def separar_marca_fim(texto: str):
    """Devolve (texto sem a marca, a_conversa_terminou)."""
    terminou = MARCA_FIM in texto or any(frase in texto.lower() for frase in FRASES_DE_FIM)
    return texto.replace(MARCA_FIM, "").strip(), terminou


# ------------------------------------------------------------------ resumo estruturado
def _modelo_do_resumo():
    """Formato fixo do resumo (o Gemini devolve exatamente estes campos)."""
    from pydantic import BaseModel

    class Alerta(BaseModel):
        tipo: str
        descricao: str

    class ResumoPreEntrevista(BaseModel):
        escala_6x1: str
        ensino_medio: str
        localizacao: str
        experiencia: str
        exemplo_cliente: str
        motivacao: str
        pretensao: str
        duvidas: str
        alertas: list[Alerta]

    return ResumoPreEntrevista


def transcrever(historico: list, nome: str) -> str:
    """Transforma o histórico em texto corrido, sem as mensagens internas do sistema."""
    linhas = []
    for m in historico:
        if m.get("oculta"):
            continue
        if m.get("autor") == "recrutador":
            quem = "Recrutadora (pessoa da equipe)"
        else:
            quem = "Happy" if m["role"] == "model" else nome
        linhas.append(f"{quem}: {m['texto']}")
    return "\n".join(linhas)


class Happy:
    """Conversa com o Gemini usando as instruções da Happy."""

    def __init__(self, api_key: str, modelo: str = MODELO_PADRAO, modelos_reserva=None):
        # Import aqui dentro para que o resto do arquivo funcione mesmo sem a biblioteca (útil em testes).
        from google import genai

        self._cliente = genai.Client(api_key=api_key)
        reservas = MODELOS_RESERVA if modelos_reserva is None else modelos_reserva
        self._modelos = [modelo] + [m for m in reservas if m and m != modelo]
        self.ultimo_modelo = None  # qual modelo respondeu por último (aparece no menu lateral)

    def responder(self, instrucoes: str, historico: list, ferramentas: list = None) -> str:
        """Gera a próxima mensagem da Happy.

        historico: lista de mensagens no formato {"role": "user" ou "model", "texto": "..."}.
        ferramentas: funções Python que a IA pode chamar (function calling), como as de agenda.
            A biblioteca do Gemini executa a função pedida e devolve o resultado para a IA
            antes de ela escrever a resposta final.
        """
        from google.genai import types

        # Mensagens seguidas do mesmo lado (ex.: conversa retomada) viram uma só, como o Gemini espera.
        conteudos = []
        for m in historico:
            texto = m["texto"]
            if m.get("autor") == "recrutador":  # a Happy precisa saber que isso não foi ela que escreveu
                texto = f"[Mensagem escrita por uma pessoa da equipe de R&S, não pela Happy]: {texto}"
            if conteudos and conteudos[-1].role == m["role"]:
                conteudos[-1].parts.append(types.Part(text=texto))
            else:
                conteudos.append(types.Content(role=m["role"], parts=[types.Part(text=texto)]))
        # O Gemini 3.8 Flash não aceita temperature/top_p/top_k: só as instruções (e as ferramentas).
        config = types.GenerateContentConfig(system_instruction=instrucoes)
        if ferramentas:
            config = types.GenerateContentConfig(system_instruction=instrucoes, tools=list(ferramentas))
        return self._gerar(conteudos, config)

    def gerar_resumo(self, historico: list, nome: str) -> dict:
        """Lê a conversa e devolve o resumo no formato fixo (dicionário)."""
        from google.genai import types

        transcricao = transcrever(historico, nome)
        requisitos = " e ".join(carregar_vaga()["requisitos"])
        config = types.GenerateContentConfig(
            system_instruction=_ler("prompts/resumo_prompt.md").replace("{{REQUISITOS}}", requisitos),
            response_mime_type="application/json",
            response_schema=_modelo_do_resumo(),
        )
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
