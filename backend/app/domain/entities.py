"""Entidades del dominio. OOP: clases con estado y comportamiento.
Las DECISIONES se delegan a funciones puras de app.core."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import ClassVar, Sequence

from ..core import permissions, pricing, qr_payload
from ..core.pricing import Descuento, TarifaDato
from ..core.validation import EntradaInfo


# ---------------------------------------------------------------- Usuarios (herencia)
@dataclass(kw_only=True)
class Usuario:
    id: int | None = None
    nombre: str
    email: str
    password_hash: str = ""
    activo: bool = True
    ROL: ClassVar[str] = ""

    @property
    def rol(self) -> str:
        return self.ROL

    def tiene_permiso(self, permiso: str) -> bool:
        return permissions.can(self.ROL, permiso)

    def actualizar_perfil(self, nombre: str | None = None, email: str | None = None) -> None:
        self.nombre = nombre or self.nombre
        self.email = email or self.email


@dataclass(kw_only=True)
class Administrador(Usuario):
    ROL: ClassVar[str] = "admin"


@dataclass(kw_only=True)
class Supervisor(Usuario):
    ROL: ClassVar[str] = "supervisor"


@dataclass(kw_only=True)
class Taquillero(Usuario):
    ROL: ClassVar[str] = "taquillero"
    puesto: str | None = None


@dataclass(kw_only=True)
class OperadorJuego(Usuario):
    ROL: ClassVar[str] = "operador"
    juego_asignado_id: int | None = None


_POR_ROL = {c.ROL: c for c in (Administrador, Supervisor, Taquillero, OperadorJuego)}


def usuario_desde_rol(rol: str, **datos) -> Usuario:
    """Fábrica: crea la subclase que corresponde al rol guardado en la BD."""
    if rol not in _POR_ROL:
        raise ValueError(f"Rol desconocido: {rol}")
    return _POR_ROL[rol](**datos)


# ---------------------------------------------------------------- Catálogos
@dataclass
class Rol:
    id: int
    nombre: str

    def puede(self, permiso: str) -> bool:
        return permissions.can(self.nombre, permiso)


@dataclass
class Juego:
    id: int
    nombre: str
    activo: bool = True

    def esta_disponible(self) -> bool:
        return self.activo


@dataclass
class Tarifa:
    """Tarifa de UN juego para un rango de edad."""
    id: int
    juego_id: int
    categoria: str
    edad_min: int
    edad_max: int
    precio: Decimal
    activa: bool = True

    def a_dato(self) -> TarifaDato:
        return TarifaDato(self.id, self.juego_id, self.categoria, self.edad_min, self.edad_max, self.precio, self.activa)

    def aplica_a(self, edad: int) -> bool:
        return self.activa and self.edad_min <= edad <= self.edad_max

    def calcular_precio(self, edad: int, descuentos: Sequence[Descuento] = ()) -> Decimal:
        if not self.aplica_a(edad):
            raise pricing.EdadSinTarifa(f"La tarifa '{self.categoria}' no aplica a la edad {edad}")
        return pricing.aplicar_descuentos(self.precio, descuentos)


# ---------------------------------------------------------------- Venta y entrada (composición)
@dataclass
class Entrada:
    """Entrada de UN solo juego: no sirve en ningún otro."""
    id: str
    tarifa_id: int
    juego_id: int
    edad_visitante: int
    precio_pagado: Decimal
    valido_hasta: datetime
    venta_id: int | None = None
    estado: str = "activa"
    usada_en: datetime | None = None
    categoria: str | None = None
    juego_nombre: str | None = None

    def a_info(self) -> EntradaInfo:
        return EntradaInfo(self.id, self.estado, self.valido_hasta, self.juego_id)

    def esta_vigente(self, ahora: datetime) -> bool:
        return self.estado == "activa" and ahora <= self.valido_hasta

    def generar_qr(self, secreto: bytes) -> str:
        """Contenido del QR: id + vigencia + firma HMAC (función pura)."""
        return qr_payload.construir_payload(self.id, self.valido_hasta.isoformat(), secreto)

    def anular(self) -> None:
        if self.estado == "usada":
            raise ValueError("No se puede anular una entrada ya usada")
        self.estado = "anulada"


@dataclass
class Venta:
    taquillero_id: int
    metodo_pago: str
    entradas: list[Entrada] = field(default_factory=list)
    id: int | None = None
    creada_en: datetime | None = None

    def agregar_entrada(self, entrada: Entrada) -> None:
        self.entradas.append(entrada)

    @property
    def total(self) -> Decimal:
        return sum((e.precio_pagado for e in self.entradas), Decimal("0.00"))


@dataclass
class Validacion:
    juego_id: int
    operador_id: int
    resultado: str                      # 'aceptada' | 'rechazada'
    entrada_id: str | None = None
    motivo: str | None = None
    validada_en: datetime | None = None

    def es_aceptada(self) -> bool:
        return self.resultado == "aceptada"


@dataclass(frozen=True)
class EscaneoReciente:
    """Una fila del historial de escaneos de un operador."""
    resultado: str
    motivo: str | None
    entrada_id: str | None
    juego: str
    categoria: str | None
    edad_visitante: int | None
    validada_en: datetime


@dataclass(frozen=True)
class EntradaResumen:
    """Una fila de la búsqueda de entradas (pantalla de anulación del supervisor)."""
    id: str
    juego: str
    categoria: str
    edad_visitante: int
    precio_pagado: Decimal
    estado: str
    creada_en: datetime
    usada_en: datetime | None
    taquillero: str
