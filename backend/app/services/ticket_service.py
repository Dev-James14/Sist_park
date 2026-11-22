"""Venta de entradas POR JUEGO. OOP: orquesta repositorios y delega el cálculo a app.core."""
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable, Sequence
from uuid import uuid4

from ..core import pricing
from ..core.permissions import ANULAR, VENDER
from ..core.pricing import Descuento, ItemPedido
from ..core.validation import vencimiento_despues_de_horas
from ..domain.entities import Entrada, EntradaResumen, Usuario, Venta
from ..domain.errors import DatoInvalido, PermisoDenegado
from ..domain.repositories import EntradaRepository, JuegoRepository, TarifaRepository, VentaRepository

METODOS_PAGO = ("efectivo", "tarjeta")
HORAS_DE_VALIDEZ = 5          # regla de negocio: la entrada vence 5 horas después de comprarla (el parque opera 24 h)
MAX_ENTRADAS_POR_VENTA = 50


def ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class LineaCotizada:
    juego_id: int
    edad: int
    categoria: str
    precio: Decimal


@dataclass(frozen=True)
class Cotizacion:
    lineas: tuple[LineaCotizada, ...]
    total: Decimal


class TicketService:
    def __init__(self, tarifas: TarifaRepository, ventas: VentaRepository, juegos: JuegoRepository,
                 entradas: EntradaRepository, secreto: bytes,
                 descuentos_para: Callable[[int], Sequence[Descuento]] = lambda n_personas: (),
                 reloj: Callable[[], datetime] = ahora_utc):
        self._tarifas, self._ventas, self._juegos, self._entradas = tarifas, ventas, juegos, entradas
        self._secreto, self._descuentos_para, self._reloj = secreto, descuentos_para, reloj

    # ---------------------------------------------------------------- cotizar (no guarda nada)
    def cotizar(self, taquillero: Usuario, pedidos: Sequence[ItemPedido]) -> Cotizacion:
        """Calcula precios con las tarifas de cada juego. El precio SIEMPRE lo decide el servidor."""
        return self._cotizar(taquillero, pedidos)[0]

    # ---------------------------------------------------------------- vender
    def vender(self, taquillero: Usuario, pedidos: Sequence[ItemPedido], metodo_pago: str) -> Venta:
        if metodo_pago not in METODOS_PAGO:
            raise DatoInvalido(f"Método de pago inválido: {metodo_pago}")
        _, detalle = self._cotizar(taquillero, pedidos)

        ahora = self._reloj()
        valido_hasta = vencimiento_despues_de_horas(ahora, horas=HORAS_DE_VALIDEZ)         # función pura
        venta = Venta(taquillero_id=taquillero.id, metodo_pago=metodo_pago)
        for pedido, tarifa, precio in detalle:
            venta.agregar_entrada(Entrada(id=str(uuid4()), tarifa_id=tarifa.id, juego_id=pedido.juego_id,
                                          edad_visitante=pedido.edad, precio_pagado=precio, valido_hasta=valido_hasta,
                                          categoria=tarifa.categoria))
        return self._ventas.guardar(venta, ahora)

    def _cotizar(self, taquillero: Usuario, pedidos: Sequence[ItemPedido]):
        if not taquillero.tiene_permiso(VENDER):
            raise PermisoDenegado("El usuario no puede vender entradas")
        if not pedidos:
            raise DatoInvalido("Debe indicar al menos una entrada")
        if len(pedidos) > MAX_ENTRADAS_POR_VENTA:
            raise DatoInvalido(f"Máximo {MAX_ENTRADAS_POR_VENTA} entradas por venta")
        disponibles = self._juegos.ids_activos()
        if any(p.juego_id not in disponibles for p in pedidos):
            raise DatoInvalido("Uno de los juegos no existe o no está disponible")

        tarifas = [t.a_dato() for t in self._tarifas.listar_activas()]
        detalle = pricing.desglose(pedidos, tarifas, self._descuentos_para(len(pedidos)))   # función pura
        lineas = tuple(LineaCotizada(p.juego_id, p.edad, t.categoria, precio) for p, t, precio in detalle)
        return Cotizacion(lineas, sum((l.precio for l in lineas), Decimal("0.00"))), detalle

    # ---------------------------------------------------------------- supervisor: buscar y anular
    def buscar_entradas(self, supervisor: Usuario, codigo: str = "", limite: int = 50) -> list[EntradaResumen]:
        if not supervisor.tiene_permiso(ANULAR):
            raise PermisoDenegado("El usuario no puede consultar ni anular entradas")
        limpio = re.sub(r"[^0-9A-Za-z]", "", codigo)          # evita comodines en la búsqueda
        return self._entradas.buscar(limpio, limite)

    def anular(self, supervisor: Usuario, entrada_id: str) -> bool:
        if not supervisor.tiene_permiso(ANULAR):
            raise PermisoDenegado("El usuario no puede anular entradas")
        return self._entradas.anular(entrada_id)

    def payload_qr(self, entrada: Entrada) -> str:
        return entrada.generar_qr(self._secreto)
