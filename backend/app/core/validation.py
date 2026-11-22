"""Reglas de acceso a un juego. FUNCIONAL: cada regla devuelve None (ok) o el motivo de rechazo."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable, Sequence
from zoneinfo import ZoneInfo

LIMA = ZoneInfo("America/Lima")

# Motivos de rechazo (se guardan en validaciones.motivo)
ANULADA = "anulada"
VENCIDA = "vencida"
USADA = "ya usada"
JUEGO_NO_INCLUIDO = "juego no incluido"
FIRMA_INVALIDA = "firma inválida"
NO_EXISTE = "entrada no existe"


@dataclass(frozen=True)
class EntradaInfo:
    """Lo mínimo que las reglas necesitan saber de una entrada."""
    id: str
    estado: str                 # 'activa' | 'usada' | 'anulada'
    valido_hasta: datetime      # con zona horaria
    juego_id: int               # la entrada vale SOLO para este juego


Regla = Callable[[EntradaInfo, datetime, int], str | None]


def no_anulada(e: EntradaInfo, ahora: datetime, juego_id: int) -> str | None:
    return ANULADA if e.estado == "anulada" else None


def no_vencida(e: EntradaInfo, ahora: datetime, juego_id: int) -> str | None:
    return VENCIDA if ahora > e.valido_hasta else None


def juego_permitido(e: EntradaInfo, ahora: datetime, juego_id: int) -> str | None:
    return None if e.juego_id == juego_id else JUEGO_NO_INCLUIDO


def no_usada(e: EntradaInfo, ahora: datetime, juego_id: int) -> str | None:
    return USADA if e.estado == "usada" else None


REGLAS_POR_DEFECTO: tuple[Regla, ...] = (no_anulada, no_vencida, juego_permitido, no_usada)


def validar(entrada: EntradaInfo, ahora: datetime, juego_id: int,
            reglas: Sequence[Regla] = REGLAS_POR_DEFECTO) -> str | None:
    """Devuelve el primer motivo de rechazo, o None si la entrada es válida."""
    return next((m for r in reglas if (m := r(entrada, ahora, juego_id))), None)


def vencimiento_despues_de_horas(ahora: datetime, horas: int = 5) -> datetime:
    """Calcula el vencimiento de una entrada a partir de la compra."""
    if ahora.tzinfo is None or ahora.utcoffset() is None:
        raise ValueError("La fecha de compra debe incluir zona horaria")
    if horas <= 0:
        raise ValueError("Las horas de validez deben ser mayores que cero")
    return ahora + timedelta(hours=horas)
