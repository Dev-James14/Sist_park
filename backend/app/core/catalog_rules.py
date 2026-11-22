"""Reglas del catálogo (juegos y tarifas). FUNCIONAL: devuelven None (ok) o el motivo."""
from decimal import Decimal
from typing import Iterable

from .pricing import TarifaDato, redondear

EDAD_MAXIMA = 120
PRECIO_MAXIMO = Decimal("9999.99")

# Categorías con las que nace un juego nuevo: (categoría, edad mín, edad máx, factor sobre el precio del adulto)
CATEGORIAS_INICIALES = (
    ("infante", 0, 2, Decimal("0")),
    ("niño", 3, 12, Decimal("0.75")),
    ("adulto", 13, 59, Decimal("1")),
    ("adulto mayor", 60, EDAD_MAXIMA, Decimal("0.5")),
)


def tarifas_iniciales(precio_adulto: Decimal) -> tuple[tuple[str, int, int, Decimal], ...]:
    """Las 4 tarifas con las que nace un juego, calculadas a partir del precio del adulto."""
    return tuple((cat, mn, mx, redondear(precio_adulto * f)) for cat, mn, mx, f in CATEGORIAS_INICIALES)


def validar_nombre_juego(nombre: str) -> str | None:
    n = nombre.strip()
    if len(n) < 2:
        return "El nombre del juego es obligatorio (mínimo 2 caracteres)"
    return "El nombre del juego es demasiado largo (máximo 80 caracteres)" if len(n) > 80 else None


def validar_precio(precio: Decimal) -> str | None:
    if precio < 0:
        return "El precio no puede ser negativo"
    if precio > PRECIO_MAXIMO:
        return f"El precio no puede superar S/ {PRECIO_MAXIMO}"
    return None if precio == redondear(precio) else "El precio admite como máximo 2 decimales"


def validar_tarifa(categoria: str, edad_min: int, edad_max: int, precio: Decimal) -> str | None:
    c = categoria.strip()
    if len(c) < 2 or len(c) > 30:
        return "La categoría debe tener entre 2 y 30 caracteres"
    if not (0 <= edad_min <= EDAD_MAXIMA and 0 <= edad_max <= EDAD_MAXIMA):
        return f"Las edades deben estar entre 0 y {EDAD_MAXIMA}"
    if edad_min > edad_max:
        return "La edad mínima no puede ser mayor que la máxima"
    return validar_precio(precio)


def tarifa_en_conflicto(edad_min: int, edad_max: int, existentes: Iterable[TarifaDato],
                        ignorar_id: int | None = None) -> TarifaDato | None:
    """Primera tarifa ACTIVA del mismo juego cuyo rango de edad se cruza con el nuevo."""
    for t in existentes:
        if t.activa and t.id != ignorar_id and edad_min <= t.edad_max and t.edad_min <= edad_max:
            return t
    return None
