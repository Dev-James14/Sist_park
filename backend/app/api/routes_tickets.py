from fastapi import APIRouter, Depends, HTTPException, Query, Response

from ..core.permissions import ANULAR, VALIDAR, VENDER
from ..core.pricing import ItemPedido
from ..core.qr_payload import codigo_corto
from ..domain.entities import Usuario
from ..infra import sql_repositories as sql
from ..services.qr_service import QRService
from ..services.ticket_service import TicketService
from ..services.validation_service import ValidationService
from .deps import get_conn, get_qr, get_tickets, get_validador, requiere, usuario_actual
from .schemas import (CotizacionOut, CotizarIn, EntradaOut, EntradaResumenOut, JuegoOut, LineaOut, RecienteOut,
                      TarifaOut, ValidarIn, ValidarOut, VentaIn, VentaOut)

router = APIRouter(tags=["entradas"])


# ------------------------------------------------------------------ consulta (cualquier sesión iniciada)
@router.get("/juegos", response_model=list[JuegoOut])
def juegos(conn=Depends(get_conn), _: Usuario = Depends(usuario_actual)):
    """Juegos disponibles para vender."""
    return [JuegoOut(id=j.id, nombre=j.nombre, activo=j.activo) for j in sql.SqlJuegos(conn).listar_activos()]


@router.get("/juegos/{juego_id}/tarifas", response_model=list[TarifaOut])
def tarifas_del_juego(juego_id: int, conn=Depends(get_conn), _: Usuario = Depends(usuario_actual)):
    """Tarifas vigentes de ESE juego (cada juego tiene las suyas)."""
    return [TarifaOut(**t.__dict__) for t in sql.SqlTarifas(conn).listar_activas(juego_id)]


# ------------------------------------------------------------------ taquillero
def _pedidos(items) -> list[ItemPedido]:
    return [ItemPedido(juego_id=i.juego_id, edad=i.edad) for i in items]


@router.post("/ventas/cotizar", response_model=CotizacionOut)
def cotizar(datos: CotizarIn, taquillero: Usuario = Depends(requiere(VENDER)),
            tickets: TicketService = Depends(get_tickets)):
    """Calcula el total SIN guardar nada (el precio lo decide siempre el servidor)."""
    c = tickets.cotizar(taquillero, _pedidos(datos.items))
    return CotizacionOut(total=c.total, lineas=[LineaOut(**l.__dict__) for l in c.lineas])


@router.post("/ventas", response_model=VentaOut)
def vender(datos: VentaIn, taquillero: Usuario = Depends(requiere(VENDER)),
           tickets: TicketService = Depends(get_tickets)):
    venta = tickets.vender(taquillero, _pedidos(datos.items), datos.metodo_pago)
    return VentaOut(id=venta.id, total=venta.total, metodo_pago=venta.metodo_pago, entradas=[
        EntradaOut(id=e.id, codigo=codigo_corto(e.id), juego_id=e.juego_id, categoria=e.categoria or "",
                   edad_visitante=e.edad_visitante, precio_pagado=e.precio_pagado,
                   valido_hasta=e.valido_hasta, qr=tickets.payload_qr(e)) for e in venta.entradas])


@router.get("/entradas/{entrada_id}/qr", response_class=Response)
def imagen_qr(entrada_id: str, _: Usuario = Depends(requiere(VENDER)), conn=Depends(get_conn),
              tickets: TicketService = Depends(get_tickets), qr: QRService = Depends(get_qr)):
    entrada = sql.SqlEntradas(conn).obtener(entrada_id)
    if entrada is None:
        raise HTTPException(404, "Entrada no encontrada")
    return Response(qr.imagen_png(tickets.payload_qr(entrada)), media_type="image/png")


# ------------------------------------------------------------------ supervisor
@router.get("/entradas", response_model=list[EntradaResumenOut])
def buscar_entradas(q: str = Query("", max_length=40), limite: int = Query(50, ge=1, le=200),
                    supervisor: Usuario = Depends(requiere(ANULAR)), tickets: TicketService = Depends(get_tickets)):
    """Busca entradas por código (las más recientes si no se indica) para poder anularlas."""
    return [EntradaResumenOut(id=e.id, codigo=codigo_corto(e.id), juego=e.juego, categoria=e.categoria,
                              edad_visitante=e.edad_visitante, precio_pagado=e.precio_pagado, estado=e.estado,
                              creada_en=e.creada_en, usada_en=e.usada_en, taquillero=e.taquillero)
            for e in tickets.buscar_entradas(supervisor, q, limite)]


@router.post("/entradas/{entrada_id}/anular")
def anular(entrada_id: str, supervisor: Usuario = Depends(requiere(ANULAR)),
           tickets: TicketService = Depends(get_tickets)):
    if not tickets.anular(supervisor, entrada_id):
        raise HTTPException(409, "La entrada no existe o ya no está activa (usada o anulada)")
    return {"anulada": True}


# ------------------------------------------------------------------ operador
@router.post("/validaciones", response_model=ValidarOut)
def validar(datos: ValidarIn, operador: Usuario = Depends(requiere(VALIDAR)),
            validador: ValidationService = Depends(get_validador)):
    r = validador.validar_qr(operador, datos.payload, datos.juego_id)
    return ValidarOut(aceptada=r.aceptada, motivo=r.motivo, codigo=r.codigo, categoria=r.categoria,
                      edad_visitante=r.edad_visitante, valido_hasta=r.valido_hasta, juego_entrada=r.juego_entrada)


@router.get("/validaciones/recientes", response_model=list[RecienteOut])
def recientes(limite: int = Query(30, ge=1, le=200), operador: Usuario = Depends(requiere(VALIDAR)),
              conn=Depends(get_conn)):
    """Historial de escaneos del operador (el más nuevo primero)."""
    return [RecienteOut(codigo=codigo_corto(e.entrada_id), aceptada=e.resultado == "aceptada", motivo=e.motivo,
                        categoria=e.categoria, edad_visitante=e.edad_visitante, juego=e.juego, hora=e.validada_en)
            for e in sql.SqlValidaciones(conn).recientes(operador.id, limite)]
