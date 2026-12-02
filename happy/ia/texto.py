"""Cuida do texto das mensagens antes e depois da IA."""

# A Happy escreve [FIM] na última mensagem quando a pré-entrevista termina (ou quando
# o recrutador vai assumir). O app tira a marca antes de mostrar ao candidato.
MARCA_FIM = "[FIM]"
# Reserva: se a IA esquecer a marca, estas frases também indicam o fim.
FRASES_DE_FIM = (
    "recrutador vai analisar suas respostas",
    "recrutador vai entrar em contato",
    "recrutador vai assumir",
)
ROTULO_RECRUTADORA = "Recrutadora (pessoa da equipe)"
AVISO_MENSAGEM_DA_EQUIPE = "[Mensagem escrita por uma pessoa da equipe de R&S, não pela Happy]"


def separar_marca_fim(texto: str):
    """Devolve (texto sem a marca, a_conversa_terminou)."""
    terminou = MARCA_FIM in texto or any(frase in texto.lower() for frase in FRASES_DE_FIM)
    return texto.replace(MARCA_FIM, "").strip(), terminou


def limpar_mensagem_do_candidato(texto: str) -> str:
    """Impede que o candidato se passe pelo sistema.

    Comandos como #INICIAR só podem vir do próprio app. Se o candidato digitar
    algo começando com #, o # é removido antes de ir para a IA.
    """
    return (texto or "").strip().lstrip("#").strip()


def transcrever(historico: list, nome: str) -> str:
    """Transforma a conversa em texto corrido (sem as mensagens internas do sistema)."""
    linhas = []
    for mensagem in historico:
        if mensagem.get("oculta"):
            continue
        if mensagem.get("autor") == "recrutador":
            quem = ROTULO_RECRUTADORA
        else:
            quem = "Happy" if mensagem["role"] == "model" else nome
        linhas.append(f"{quem}: {mensagem['texto']}")
    return "\n".join(linhas)


def texto_para_ia(mensagem: dict) -> str:
    """O texto de uma mensagem como a IA deve ler (avisa quando foi a recrutadora que escreveu)."""
    if mensagem.get("autor") == "recrutador":
        return f"{AVISO_MENSAGEM_DA_EQUIPE}: {mensagem['texto']}"
    return mensagem["texto"]
