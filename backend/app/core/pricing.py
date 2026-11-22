"""Precios por juego y edad, y descuentos. FUNCIONAL: funciones puras, sin E/S."""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from functools import reduce
from typing import Callable, Iterable, Sequence

Descuento = Callable[[Decimal], Decimal]
CENTAVO = Decimal("0.01")


@dataclass(frozen=True)
class TarifaDato:
    """Dato inmutable que viaja por el núcleo funcional. Cada tarifa pertenece a UN juego."""
    id: int
    juego_id: int
    categoria: str
    edad_min: int
    edad_max: int
    precio: Decimal
    activa: bool = True


@dataclass(frozen=True)
class ItemPedido:
    """Una entrada pedida: para qué juego y para qué edad."""
    juego_id: int
    edad: int


class EdadSinTarifa(ValueError):
    """No existe una tarifa activa para esa edad en ese juego."""


def redondear(monto: Decimal) -> Decimal:
    return monto.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def tarifas_de_juego(tarifas: Iterable[TarifaDato], juego_id: int) -> tuple[TarifaDato, ...]:
    return tuple(t for t in tarifas if t.juego_id == juego_id)


def buscar_tarifa(edad: int, tarifas: Iterable[TarifaDato], juego_id: int | None = None) -> TarifaDato:
    """Tarifa activa que corresponde a la edad (y al juego, si se indica)."""
    for t in tarifas:
        if t.activa and (juego_id is None or t.juego_id == juego_id) and t.edad_min <= edad <= t.edad_max:
            return t
    donde = "" if juego_id is None else " en este juego"
    raise EdadSinTarifa(f"No hay tarifa activa para la edad {edad}{donde}")


def precio_por_edad(edad: int, tarifas: Iterable[TarifaDato], juego_id: int | None = None) -> Decimal:
    return buscar_tarifa(edad, tarifas, juego_id).precio


# ---- Descuentos: funciones que se componen ----
def descuento_porcentaje(pct: Decimal) -> Descuento:
    return lambda precio: redondear(precio * (Decimal(1) - pct))


def descuento_grupo(n_personas: int, minimo: int = 10, pct: Decimal = Decimal("0.10")) -> Descuento:
    return descuento_porcentaje(pct) if n_personas >= minimo else (lambda precio: precio)


def aplicar_descuentos(precio: Decimal, descuentos: Sequence[Descuento] = ()) -> Decimal:
    return reduce(lambda p, d: d(p), descuentos, precio)


def desglose(pedidos: Sequence[ItemPedido], tarifas: Sequence[TarifaDato],
             descuentos: Sequence[Descuento] = ()) -> tuple[tuple[ItemPedido, TarifaDato, Decimal], ...]:
    """Por cada entrada pedida: (pedido, tarifa aplicada, precio final)."""
    return tuple(
        (p, t, aplicar_descuentos(t.precio, descuentos))
        for p, t in ((p, buscar_tarifa(p.edad, tarifas, p.juego_id)) for p in pedidos)
    )


def total_venta(pedidos: Sequence[ItemPedido], tarifas: Sequence[TarifaDato],
                descuentos: Sequence[Descuento] = ()) -> Decimal:
    return sum((precio for _, _, precio in desglose(pedidos, tarifas, descuentos)), Decimal("0.00"))
