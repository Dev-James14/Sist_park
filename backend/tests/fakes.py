"""Repositorios en memoria para probar los servicios SIN base de datos."""
from copy import deepcopy
from datetime import datetime
from decimal import Decimal

from app.core.metrics import ValidacionRegistro, VentaRegistro
from app.domain.entities import EntradaResumen, EscaneoReciente, Entrada, Juego, Tarifa, Usuario, Validacion, Venta
from app.domain.repositories import (EntradaRepository, JuegoRepository, ReporteRepository, TarifaRepository,
                                     UsuarioRepository, ValidacionRepository, VentaRepository)

JUEGOS = [Juego(1, "Tagada"), Juego(2, "Gusanito"), Juego(3, "Carrusel")]


def _tarifas_de(juego_id: int, adulto: str) -> list[Tarifa]:
    """Cada juego tiene SUS tarifas: el precio del adulto cambia de un juego a otro."""
    base = Decimal(adulto)
    return [Tarifa(juego_id * 10 + 1, juego_id, "infante", 0, 2, Decimal("0.00")),
            Tarifa(juego_id * 10 + 2, juego_id, "niño", 3, 12, base * Decimal("0.75")),
            Tarifa(juego_id * 10 + 3, juego_id, "adulto", 13, 59, base),
            Tarifa(juego_id * 10 + 4, juego_id, "adulto mayor", 60, 120, base * Decimal("0.5"))]


TARIFAS = _tarifas_de(1, "8.00") + _tarifas_de(2, "5.00") + _tarifas_de(3, "4.00")


class MemTarifas(TarifaRepository):
    def __init__(self, tarifas=None): self.data = {t.id: t for t in deepcopy(TARIFAS if tarifas is None else tarifas)}
    def listar_activas(self, juego_id=None):
        return [t for t in self.data.values() if t.activa and (juego_id is None or t.juego_id == juego_id)]
    def listar_de_juego(self, juego_id): return [t for t in self.data.values() if t.juego_id == juego_id]
    def por_id(self, tarifa_id): return self.data.get(tarifa_id)
    def crear(self, tarifa):
        tarifa.id = max(self.data, default=0) + 1
        self.data[tarifa.id] = tarifa
        return tarifa
    def actualizar(self, tarifa): self.data[tarifa.id] = tarifa


class MemJuegos(JuegoRepository):
    def __init__(self, juegos=None): self.data = {j.id: j for j in deepcopy(JUEGOS if juegos is None else juegos)}
    def ids_activos(self): return frozenset(j.id for j in self.data.values() if j.activo)
    def listar_activos(self): return [j for j in self.data.values() if j.activo]
    def listar_todos(self): return list(self.data.values())
    def por_id(self, juego_id): return self.data.get(juego_id)
    def crear(self, juego):
        juego.id = max(self.data, default=0) + 1
        self.data[juego.id] = juego
        return juego
    def actualizar(self, juego): self.data[juego.id] = juego
    def nombre_existe(self, nombre, excluir_id=None):
        return any(j.nombre.lower() == nombre.lower() and j.id != excluir_id for j in self.data.values())


class MemEntradas(EntradaRepository):
    def __init__(self): self.data: dict[str, Entrada] = {}

    def obtener(self, entrada_id): return self.data.get(entrada_id)

    def marcar_usada(self, entrada_id, ahora):
        e = self.data.get(entrada_id)
        if e and e.estado == "activa" and e.valido_hasta >= ahora:
            e.estado, e.usada_en = "usada", ahora
            return True
        return False

    def anular(self, entrada_id):
        e = self.data.get(entrada_id)
        if e and e.estado == "activa":
            e.estado = "anulada"
            return True
        return False

    def buscar(self, codigo, limite):
        coincidencias = [e for e in self.data.values() if e.id.replace("-", "").upper().startswith(codigo.upper())]
        return [EntradaResumen(e.id, e.juego_nombre or f"Juego {e.juego_id}", e.categoria or "", e.edad_visitante,
                               e.precio_pagado, e.estado, e.valido_hasta, e.usada_en, "Rosa")
                for e in coincidencias][:limite]


class MemVentas(VentaRepository):
    def __init__(self, entradas: MemEntradas):
        self.entradas, self.ventas = entradas, []

    def guardar(self, venta: Venta, ahora: datetime) -> Venta:
        venta.id, venta.creada_en = len(self.ventas) + 1, ahora
        for e in venta.entradas:
            e.venta_id = venta.id
            self.entradas.data[e.id] = e
        self.ventas.append(venta)
        return venta


class MemValidaciones(ValidacionRepository):
    def __init__(self): self.registros: list[Validacion] = []

    def registrar(self, validacion, ahora):
        validacion.validada_en = ahora
        self.registros.append(validacion)

    def recientes(self, operador_id, limite):
        propios = [v for v in self.registros if v.operador_id == operador_id]
        return [EscaneoReciente(v.resultado, v.motivo, v.entrada_id, f"Juego {v.juego_id}", None, None, v.validada_en)
                for v in reversed(propios)][:limite]


class MemReportes(ReporteRepository):
    def __init__(self, ventas=(), validaciones=()): self._v, self._val = list(ventas), list(validaciones)
    def ventas(self, desde, hasta): return self._v
    def validaciones(self, desde, hasta): return self._val


class MemUsuarios(UsuarioRepository):
    def __init__(self, usuarios=()):
        self.data: dict[int, Usuario] = {u.id: u for u in usuarios}
        self._sig = max(self.data, default=0) + 1

    def por_email(self, email): return next((u for u in self.data.values() if u.email.lower() == email.lower()), None)
    def por_id(self, usuario_id): return self.data.get(usuario_id)
    def listar(self): return list(self.data.values())

    def crear(self, usuario):
        usuario.id, self._sig = self._sig, self._sig + 1
        self.data[usuario.id] = usuario
        return usuario

    def actualizar(self, usuario): self.data[usuario.id] = usuario

    def email_existe(self, email, excluir_id=None):
        return any(u.email.lower() == email.lower() and u.id != excluir_id for u in self.data.values())

    def contar_admins_activos(self): return sum(1 for u in self.data.values() if u.rol == "admin" and u.activo)

    def cambiar_password(self, usuario_id, password_hash): self.data[usuario_id].password_hash = password_hash
