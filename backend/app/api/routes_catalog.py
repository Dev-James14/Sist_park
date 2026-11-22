"""Administración de juegos y de las tarifas de cada juego (solo el rol con permiso 'tarifas')."""
from fastapi import APIRouter, Depends

from ..core.permissions import TARIFAS
from ..domain.entities import Usuario
from ..services.catalog_service import CatalogService
from .deps import get_catalog, requiere
from .schemas import JuegoNuevo, JuegoOut, JuegoUpdate, TarifaNueva, TarifaOut, TarifaUpdate

router = APIRouter(prefix="/admin", tags=["administración de juegos y tarifas"])


@router.get("/juegos", response_model=list[JuegoOut])
def listar_juegos(admin: Usuario = Depends(requiere(TARIFAS)), svc: CatalogService = Depends(get_catalog)):
    """Todos los juegos, también los desactivados."""
    return [JuegoOut(id=j.id, nombre=j.nombre, activo=j.activo) for j in svc.listar_juegos(admin)]


@router.post("/juegos", response_model=JuegoOut, status_code=201)
def crear_juego(datos: JuegoNuevo, admin: Usuario = Depends(requiere(TARIFAS)), svc: CatalogService = Depends(get_catalog)):
    j = svc.crear_juego(admin, datos.nombre, datos.precio_adulto)
    return JuegoOut(id=j.id, nombre=j.nombre, activo=j.activo)


@router.put("/juegos/{juego_id}", response_model=JuegoOut)
def actualizar_juego(juego_id: int, datos: JuegoUpdate, admin: Usuario = Depends(requiere(TARIFAS)),
                     svc: CatalogService = Depends(get_catalog)):
    j = svc.actualizar_juego(admin, juego_id, datos.nombre, datos.activo)
    return JuegoOut(id=j.id, nombre=j.nombre, activo=j.activo)


@router.get("/juegos/{juego_id}/tarifas", response_model=list[TarifaOut])
def listar_tarifas(juego_id: int, admin: Usuario = Depends(requiere(TARIFAS)), svc: CatalogService = Depends(get_catalog)):
    """Todas las tarifas del juego, también las desactivadas."""
    return [TarifaOut(**t.__dict__) for t in svc.listar_tarifas(admin, juego_id)]


@router.post("/juegos/{juego_id}/tarifas", response_model=TarifaOut, status_code=201)
def crear_tarifa(juego_id: int, datos: TarifaNueva, admin: Usuario = Depends(requiere(TARIFAS)),
                 svc: CatalogService = Depends(get_catalog)):
    return TarifaOut(**svc.crear_tarifa(admin, juego_id, datos.categoria, datos.edad_min, datos.edad_max, datos.precio).__dict__)


@router.put("/tarifas/{tarifa_id}", response_model=TarifaOut)
def actualizar_tarifa(tarifa_id: int, datos: TarifaUpdate, admin: Usuario = Depends(requiere(TARIFAS)),
                      svc: CatalogService = Depends(get_catalog)):
    return TarifaOut(**svc.actualizar_tarifa(admin, tarifa_id, datos.categoria, datos.edad_min, datos.edad_max,
                                             datos.precio, datos.activa).__dict__)
