"""Datas e horários, sempre no fuso de São Paulo.

Os horários da agenda chegam da planilha como texto (data "01/03/2027" e
horário "10:00"); estas funções transformam em data de verdade.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
NUNCA = datetime.max.replace(tzinfo=FUSO)  # usado para ordenar horários que não deu para ler


def agora() -> str:
    """Data e hora de agora, como texto (ex.: "02/12/2026 18:30")."""
    return datetime.now(FUSO).strftime("%d/%m/%Y %H:%M")


def quando(horario: dict):
    """Converte {"data": "01/03/2027", "horario": "10:00"} em data e hora. None se não der."""
    try:
        texto = f"{horario.get('data', '').strip()} {horario.get('horario', '').strip()}"
        return datetime.strptime(texto, "%d/%m/%Y %H:%M").replace(tzinfo=FUSO)
    except ValueError:
        return None


def dia_da_semana(horario: dict) -> str:
    """Ex.: "segunda-feira". Vazio se a data não puder ser lida."""
    momento = quando(horario)
    return DIAS_DA_SEMANA[momento.weekday()] if momento else ""


def ja_passou(horario: dict) -> bool:
    momento = quando(horario)
    return bool(momento and momento <= datetime.now(FUSO))
