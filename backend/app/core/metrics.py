"""Agregaciones del dashboard. FUNCIONAL: reciben registros y devuelven diccionarios."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Iterable

from .validation import LIMA


@dataclass(frozen=True)
class VentaRegistro:
    fecha: datetime
    categoria: str
    precio: Decimal
    taquillero: str
    juego: str = "—"


@dataclass(frozen=True)
class ValidacionRegistro:
    fecha: datetime
    juego: str
    resultado: str          # 'aceptada' | 'rechazada'


def ventas_por_categoria(ventas: Iterable[VentaRegistro]) -> dict[str, int]:
    return dict(Counter(v.categoria for v in ventas))


def ingresos_por_dia(ventas: Iterable[VentaRegistro]) -> dict[date, Decimal]:
    acc: dict[date, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for v in ventas:
        acc[v.fecha.astimezone(LIMA).date()] += v.precio
    return dict(sorted(acc.items()))


def ingresos_por_taquillero(ventas: Iterable[VentaRegistro]) -> dict[str, Decimal]:
    acc: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for v in ventas:
        acc[v.taquillero] += v.precio
    return dict(acc)


def ingresos_por_juego(ventas: Iterable[VentaRegistro]) -> dict[str, Decimal]:
    acc: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for v in ventas:
        acc[v.juego] += v.precio
    return dict(sorted(acc.items(), key=lambda kv: kv[1], reverse=True))


def afluencia_por_hora(validaciones: Iterable[ValidacionRegistro]) -> dict[int, int]:
    aceptadas = (v for v in validaciones if v.resultado == "aceptada")
    return dict(sorted(Counter(v.fecha.astimezone(LIMA).hour for v in aceptadas).items()))
