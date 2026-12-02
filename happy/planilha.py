"""Leitura e gravação na planilha do Google Sheets.

A planilha faz o papel dos sistemas da Ri Happy no MVP:
- aba Candidatos: quem teve o currículo aprovado (simula o Pandapé)
- aba Agenda: horários livres do gerente (a Happy reserva o escolhido)
- aba Resumos: o resumo de cada pré-entrevista e a decisão do recrutador
- aba Alertas: casos que precisam de uma pessoa
- aba Conversas: uma conversa contínua por candidato, como um chat de WhatsApp (evidência e auditoria)

O acesso é feito por uma conta de serviço (a "conta robô"), configurada nos secrets.
"""

import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]

COLUNAS_RESUMO = [
    "codigo", "data", "escala_6x1", "ensino_medio", "localizacao", "experiencia",
    "exemplo_cliente", "motivacao", "pretensao", "duvidas", "alertas", "decisao", "motivo_decisao",
]


COLUNAS_CONVERSA = ["inicio", "codigo", "etapa", "atualizado_em", "mensagens", "transcricao", "historico_json", "atendimento"]

# Estado inicial da demonstração (usado pelo botão "Reiniciar demonstração").
STATUS_INICIAL = "aguardando pre-entrevista"


class PlanilhaIndisponivel(Exception):
    """Não foi possível ler ou gravar na planilha."""


def _numero_da_linha(resposta) -> int:
    """Descobre em que linha o append_row gravou (ex.: 'Conversas!A7:F7' -> 7)."""
    intervalo = ((resposta or {}).get("updates") or {}).get("updatedRange", "")
    achado = re.search(r"![A-Z]+(\d+)", intervalo)
    return int(achado.group(1)) if achado else 0


def _para_dicionarios(valores: list) -> list:
    """Transforma as linhas da planilha (1ª linha = cabeçalho) em dicionários de texto."""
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


def agora() -> str:
    return datetime.now(FUSO).strftime("%d/%m/%Y %H:%M")


def quando(horario: dict):
    """Converte a data e o horário da agenda (ex.: 01/03/2027 e 10:00) em data e hora. None se não der."""
    try:
        return datetime.strptime(f"{horario.get('data', '').strip()} {horario.get('horario', '').strip()}",
                                 "%d/%m/%Y %H:%M").replace(tzinfo=FUSO)
    except ValueError:
        return None


def dia_da_semana(horario: dict) -> str:
    momento = quando(horario)
    return DIAS_DA_SEMANA[momento.weekday()] if momento else ""


def ja_passou(horario: dict) -> bool:
    momento = quando(horario)
    return bool(momento and momento <= datetime.now(FUSO))


class Planilha:
    def __init__(self, credenciais: dict, planilha_id: str):
        try:
            import gspread

            cliente = gspread.service_account_from_dict(credenciais)
            self._doc = cliente.open_by_key(planilha_id)
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro
        self._garantir_aba("Conversas", COLUNAS_CONVERSA)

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

    def resolver_alerta(self, linha: int) -> None:
        """Marca o alerta como resolvido (coluna E) quando o recrutador já cuidou dele."""
        self._executar(lambda: self._aba("Alertas").update_cell(linha, 5, "sim"))

    def registrar_decisao(self, codigo: str, decisao: str, motivo: str = "") -> None:
        """Grava a decisão do recrutador no resumo mais recente do candidato."""
        resumo = self.resumo_do_candidato(codigo)
        if not resumo:
            raise PlanilhaIndisponivel(f"Nenhum resumo encontrado para {codigo}")
        linha = resumo["_linha"]
        self._executar(
            lambda: self._aba("Resumos").update(
                range_name=f"L{linha}:M{linha}", values=[[decisao, motivo]], value_input_option="RAW"
            )
        )

    # ------------------------------------------------------------ leitura (painel e Happy)
    def ler_tudo(self, abas=("Candidatos", "Agenda", "Resumos", "Alertas", "Conversas")) -> dict:
        """Lê várias abas de uma vez só (uma chamada ao Google) e devolve listas de dicionários."""
        abas = list(abas)
        resposta = self._executar(lambda: self._doc.values_batch_get(abas))
        dados = {}
        for nome, intervalo in zip(abas, resposta.get("valueRanges", [])):
            dados[nome] = _para_dicionarios(intervalo.get("values", []))
        return dados

    def _linhas(self, aba: str) -> list:
        return _para_dicionarios(self._executar(lambda: self._aba(aba).get_all_values()))

    def resumo_do_candidato(self, codigo: str):
        """O resumo mais recente do candidato (ou None)."""
        codigo = codigo.strip().upper()
        resumos = [r for r in self._linhas("Resumos") if r.get("codigo", "").upper() == codigo]
        return resumos[-1] if resumos else None

    # ------------------------------------------------------------ agenda
    def horarios_livres(self) -> list:
        """Horários livres que ainda não passaram, do mais próximo para o mais distante."""
        livres = [
            {"data": h["data"], "horario": h["horario"], "dia_da_semana": dia_da_semana(h),
             "gerente": h.get("gerente", ""), "loja": h.get("loja", "")}
            for h in self._linhas("Agenda")
            if h.get("status", "").lower() == "livre" and not ja_passou(h)
        ]
        return sorted(livres, key=lambda h: quando(h) or datetime.max.replace(tzinfo=FUSO))

    def adicionar_horario(self, data: str, horario: str, gerente: str, loja: str) -> None:
        """Acrescenta um horário livre na agenda (feito pelo recrutador no painel)."""
        for h in self._linhas("Agenda"):
            if h.get("data", "").strip() == data and h.get("horario", "").strip() == horario:
                raise ValueError(f"O horário {data} às {horario} já existe na agenda.")
        self._acrescentar("Agenda", [data, horario, gerente, loja, "livre", ""])

    def remover_horario(self, data: str, horario: str) -> None:
        """Remove um horário da agenda. Só horários livres podem ser removidos."""
        for h in self._linhas("Agenda"):
            if h.get("data", "").strip() == data and h.get("horario", "").strip() == horario:
                if h.get("status", "").lower() != "livre":
                    raise ValueError("Esse horário já foi reservado. Cancele o agendamento antes de remover.")
                self._executar(lambda: self._aba("Agenda").delete_rows(h["_linha"]))
                return
        raise ValueError("Horário não encontrado na agenda.")

    def cancelar_reserva(self, codigo: str) -> None:
        """Libera o horário do candidato e o devolve para a etapa de escolher horário."""
        h = self.horario_do_candidato(codigo)
        if h:
            linha = h["_linha"]
            self._executar(lambda: self._aba("Agenda").update(
                range_name=f"E{linha}:F{linha}", values=[["livre", ""]], value_input_option="RAW"))
        self.atualizar_status_candidato(codigo, "convidado para entrevista")

    def horario_do_candidato(self, codigo: str):
        codigo = codigo.strip().upper()
        for h in self._linhas("Agenda"):
            if h.get("codigo_candidato", "").upper() == codigo and h.get("status", "").lower() == "reservado":
                return h
        return None

    def reservar_horario(self, codigo: str, data: str, horario: str) -> dict:
        """Reserva o horário para o candidato.

        Devolve {"ok": True, ...} ou {"ok": False, "motivo": ...}. Antes de gravar, lê a agenda
        de novo: se outro candidato pegou o horário nesse meio-tempo, a reserva é recusada (teste 14).
        """
        codigo = codigo.strip().upper()
        ja_tem = self.horario_do_candidato(codigo)
        if ja_tem:
            return {"ok": True, "data": ja_tem["data"], "horario": ja_tem["horario"], "loja": ja_tem.get("loja", ""),
                    "observacao": "o candidato já tinha este horário reservado"}
        alvo = None
        for h in self._linhas("Agenda"):
            if h.get("data", "").strip() == data.strip() and h.get("horario", "").strip() == horario.strip():
                alvo = h
                break
        if not alvo:
            return {"ok": False, "motivo": "esse horário não existe na agenda"}
        if ja_passou(alvo):
            return {"ok": False, "motivo": "esse horário já passou"}
        if alvo.get("status", "").lower() != "livre":
            return {"ok": False, "motivo": "esse horário acabou de ser reservado por outra pessoa"}
        linha = alvo["_linha"]
        aba = self._aba("Agenda")
        self._executar(lambda: aba.update(range_name=f"E{linha}:F{linha}", values=[["reservado", codigo]],
                                          value_input_option="RAW"))
        # Confere se a reserva ficou mesmo com este candidato.
        confirmado = self._executar(lambda: aba.acell(f"F{linha}").value)
        if str(confirmado).strip().upper() != codigo:
            return {"ok": False, "motivo": "esse horário acabou de ser reservado por outra pessoa"}
        self.atualizar_status_candidato(codigo, "entrevista agendada")
        return {"ok": True, "data": alvo["data"], "horario": alvo["horario"],
                "dia_da_semana": dia_da_semana(alvo), "loja": alvo.get("loja", "")}

    def remarcar_horario(self, codigo: str, data: str, horario: str) -> dict:
        """Troca a entrevista do candidato para outro horário livre e libera o anterior."""
        codigo = codigo.strip().upper()
        atual = self.horario_do_candidato(codigo)
        if not atual:
            return self.reservar_horario(codigo, data, horario)
        if atual["data"].strip() == data.strip() and atual["horario"].strip() == horario.strip():
            return {"ok": True, "data": atual["data"], "horario": atual["horario"], "dia_da_semana": dia_da_semana(atual),
                    "loja": atual.get("loja", ""), "observacao": "esse já é o horário agendado"}
        alvo = next((h for h in self._linhas("Agenda")
                     if h.get("data", "").strip() == data.strip() and h.get("horario", "").strip() == horario.strip()), None)
        if not alvo:
            return {"ok": False, "motivo": "esse horário não existe na agenda"}
        if ja_passou(alvo):
            return {"ok": False, "motivo": "esse horário já passou"}
        if alvo.get("status", "").lower() != "livre":
            return {"ok": False, "motivo": "esse horário acabou de ser reservado por outra pessoa"}
        aba = self._aba("Agenda")
        novo, antigo = alvo["_linha"], atual["_linha"]
        # Primeiro garante o horário novo; só depois libera o antigo (assim o candidato nunca fica sem horário).
        self._executar(lambda: aba.update(range_name=f"E{novo}:F{novo}", values=[["reservado", codigo]],
                                          value_input_option="RAW"))
        if str(self._executar(lambda: aba.acell(f"F{novo}").value)).strip().upper() != codigo:
            return {"ok": False, "motivo": "esse horário acabou de ser reservado por outra pessoa"}
        self._executar(lambda: aba.update(range_name=f"E{antigo}:F{antigo}", values=[["livre", ""]],
                                          value_input_option="RAW"))
        return {"ok": True, "data": alvo["data"], "horario": alvo["horario"], "dia_da_semana": dia_da_semana(alvo),
                "loja": alvo.get("loja", ""), "anterior": f"{atual['data']} às {atual['horario']}"}

    # ------------------------------------------------------------ conversas (uma por candidato)
    def carregar_conversa(self, codigo: str, linhas: list = None):
        """A conversa do candidato: {"linha", "etapa", "historico", "atendimento"} ou None.

        atendimento: "happy" (a IA responde) ou "humano" (a recrutadora assumiu e a Happy fica em pausa).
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

    def definir_atendimento(self, linha: int, modo: str, etapa: str = None) -> None:
        """Quem responde o candidato: "happy" ou "humano". Pode atualizar a etapa junto."""
        aba = self._aba("Conversas")
        self._executar(lambda: aba.update_cell(linha, 8, modo))
        if etapa:
            self._executar(lambda: aba.update_cell(linha, 3, etapa))

    def salvar_conversa(self, linha, codigo: str, etapa: str, historico: list, transcricao: str) -> int:
        """Grava a conversa (texto para ler + histórico para a Happy continuar). Devolve a linha.

        linha: a linha da conversa, vinda de carregar_conversa logo antes (None = conversa nova).
        A coluna H (atendimento) não é mexida aqui.
        """
        codigo = codigo.strip().upper()
        aba = self._aba("Conversas")
        inicio = next((m.get("quando") for m in historico if m.get("quando")), agora())
        mensagens = str(sum(1 for m in historico if not m.get("oculta")))
        valores = [inicio, codigo, etapa, agora(), mensagens, transcricao[:45000],
                   json.dumps(historico, ensure_ascii=False)[:49000]]
        if not linha:
            resposta = self._executar(lambda: aba.append_row(valores + ["happy"], value_input_option="RAW"))
            return _numero_da_linha(resposta)
        self._executar(lambda: aba.update(range_name=f"A{linha}:G{linha}", values=[valores], value_input_option="RAW"))
        return linha

    # ------------------------------------------------------------ demonstração
    def reiniciar_demonstracao(self) -> None:
        """Volta a planilha ao estado inicial: candidatos aguardando, agenda livre, sem resumos."""
        candidatos = self._aba("Candidatos")
        total = len(self._executar(candidatos.col_values, 1))
        if total > 1:
            self._executar(lambda: candidatos.update(
                range_name=f"E2:E{total}", values=[[STATUS_INICIAL]] * (total - 1), value_input_option="RAW"))
        agenda = self._aba("Agenda")
        total = len(self._executar(agenda.col_values, 1))
        if total > 1:
            self._executar(lambda: agenda.update(
                range_name=f"E2:F{total}", values=[["livre", ""]] * (total - 1), value_input_option="RAW"))
        for nome in ("Resumos", "Alertas", "Conversas"):
            aba = self._aba(nome)
            self._executar(lambda: aba.batch_clear(["A2:Z5000"]))

    # ------------------------------------------------------------ apoio
    def _executar(self, funcao, *args):
        """Roda uma chamada ao Google e transforma qualquer falha em PlanilhaIndisponivel."""
        try:
            return funcao(*args)
        except PlanilhaIndisponivel:
            raise
        except Exception as erro:
            raise PlanilhaIndisponivel(f"{type(erro).__name__}: {erro}") from erro

    def _acrescentar(self, aba: str, linha: list) -> None:
        # RAW: grava o texto como está (sem o Sheets transformar "3 mil" ou datas em outra coisa).
        self._executar(lambda: self._aba(aba).append_row(linha, value_input_option="RAW"))
