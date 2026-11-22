"""Modelos de entrada/salida de la API (Pydantic)."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str
    password: str


class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: str
    rol: str
    activo: bool = True
    puesto: str | None = None
    juego_asignado_id: int | None = None


def usuario_a_out(u) -> UsuarioOut:
    """Nunca incluye password_hash."""
    return UsuarioOut(id=u.id, nombre=u.nombre, email=u.email, rol=u.rol, activo=u.activo,
                      puesto=getattr(u, "puesto", None), juego_asignado_id=getattr(u, "juego_asignado_id", None))


RolNombre = Literal["admin", "supervisor", "taquillero", "operador"]


class UsuarioIn(BaseModel):
    nombre: str = Field(max_length=100)
    email: str = Field(max_length=120)
    password: str = Field(max_length=128)
    rol: RolNombre
    puesto: str | None = Field(default=None, max_length=40)
    juego_asignado_id: int | None = None


class UsuarioUpdate(BaseModel):
    nombre: str = Field(max_length=100)
    email: str = Field(max_length=120)
    rol: RolNombre
    activo: bool = True
    puesto: str | None = Field(default=None, max_length=40)
    juego_asignado_id: int | None = None


class PasswordIn(BaseModel):
    password: str = Field(max_length=128)


class RolOut(BaseModel):
    nombre: str
    permisos: list[str]


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    usuario: UsuarioOut


class JuegoOut(BaseModel):
    id: int
    nombre: str
    activo: bool = True


class TarifaOut(BaseModel):
    id: int
    juego_id: int
    categoria: str
    edad_min: int
    edad_max: int
    precio: Decimal
    activa: bool = True


# Límites del precio como Decimal (no float) para que Pydantic los compare sin sorpresas
PRECIO = dict(ge=Decimal("0"), le=Decimal("9999.99"), decimal_places=2)


class JuegoNuevo(BaseModel):
    nombre: str = Field(max_length=80)
    precio_adulto: Decimal = Field(**PRECIO)   # de aquí salen las 4 categorías iniciales


class JuegoUpdate(BaseModel):
    nombre: str = Field(max_length=80)
    activo: bool = True


class TarifaNueva(BaseModel):
    categoria: str = Field(max_length=30)
    edad_min: int = Field(ge=0, le=120)
    edad_max: int = Field(ge=0, le=120)
    precio: Decimal = Field(**PRECIO)


class TarifaUpdate(TarifaNueva):
    activa: bool = True


class PedidoIn(BaseModel):
    juego_id: int
    edad: int = Field(ge=0, le=120)


class LineaOut(BaseModel):
    juego_id: int
    edad: int
    categoria: str
    precio: Decimal


class CotizacionOut(BaseModel):
    lineas: list[LineaOut]
    total: Decimal


class VentaIn(BaseModel):
    # El cliente NUNCA envía precios: solo juego y edad de cada entrada; el servidor calcula
    items: list[PedidoIn] = Field(min_length=1, max_length=50)
    metodo_pago: Literal["efectivo", "tarjeta"]


class CotizarIn(BaseModel):
    items: list[PedidoIn] = Field(min_length=1, max_length=50)


class EntradaOut(BaseModel):
    id: str
    codigo: str                  # código corto (8 caracteres) que se imprime bajo el QR
    juego_id: int
    categoria: str
    edad_visitante: int
    precio_pagado: Decimal
    valido_hasta: datetime
    qr: str                      # contenido del QR (el frontend o /entradas/{id}/qr lo dibuja)


class VentaOut(BaseModel):
    id: int
    total: Decimal
    metodo_pago: str
    entradas: list[EntradaOut]


class ValidarIn(BaseModel):
    payload: str
    juego_id: int


class ValidarOut(BaseModel):
    aceptada: bool
    motivo: str | None = None
    codigo: str | None = None
    categoria: str | None = None
    edad_visitante: int | None = None
    valido_hasta: datetime | None = None
    juego_entrada: str | None = None     # el juego para el que SÍ vale la entrada


class RecienteOut(BaseModel):
    codigo: str | None = None
    aceptada: bool
    motivo: str | None = None
    categoria: str | None = None
    edad_visitante: int | None = None
    juego: str
    hora: datetime


class EntradaResumenOut(BaseModel):
    id: str
    codigo: str
    juego: str
    categoria: str
    edad_visitante: int
    precio_pagado: Decimal
    estado: str
    creada_en: datetime
    usada_en: datetime | None = None
    taquillero: str


class ResumenOut(BaseModel):
    total_ingresos: Decimal
    entradas_vendidas: int
    ingresos_por_dia: dict[date, Decimal]
    ventas_por_categoria: dict[str, int]
    ingresos_por_taquillero: dict[str, Decimal]
    ingresos_por_juego: dict[str, Decimal]
    afluencia_por_hora: dict[int, int]
