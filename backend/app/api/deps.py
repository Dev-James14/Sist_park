"""Dependencias de FastAPI: conexión por petición, servicios y control de acceso por rol."""
from collections.abc import Iterator
from functools import lru_cache

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import Connection, Engine

from ..config import Settings, cargar_settings
from ..core.permissions import can
from ..domain.entities import Usuario
from ..infra import db, sql_repositories as sql
from ..services.auth_service import AuthService, CredencialesInvalidas
from ..services.catalog_service import CatalogService
from ..services.dashboard_service import DashboardService
from ..services.qr_service import QRService
from ..services.ticket_service import TicketService
from ..services.user_service import UserService
from ..services.validation_service import ValidationService

bearer = HTTPBearer(auto_error=False)


@lru_cache
def get_settings() -> Settings:
    return cargar_settings()


@lru_cache
def get_engine() -> Engine:
    return db.crear_engine(get_settings().database_url)


def get_conn() -> Iterator[Connection]:
    yield from db.conexion_por_peticion(get_engine())


def get_auth(conn: Connection = Depends(get_conn), s: Settings = Depends(get_settings)) -> AuthService:
    return AuthService(sql.SqlUsuarios(conn), s.jwt_secret, s.jwt_minutos)


def get_tickets(conn: Connection = Depends(get_conn), s: Settings = Depends(get_settings)) -> TicketService:
    return TicketService(sql.SqlTarifas(conn), sql.SqlVentas(conn), sql.SqlJuegos(conn), sql.SqlEntradas(conn), s.qr_secret)


def get_validador(conn: Connection = Depends(get_conn), s: Settings = Depends(get_settings)) -> ValidationService:
    return ValidationService(sql.SqlEntradas(conn), sql.SqlValidaciones(conn), s.qr_secret)


def get_dashboard(conn: Connection = Depends(get_conn)) -> DashboardService:
    return DashboardService(sql.SqlReportes(conn))


def get_users(conn: Connection = Depends(get_conn)) -> UserService:
    return UserService(sql.SqlUsuarios(conn), sql.SqlJuegos(conn))


def get_catalog(conn: Connection = Depends(get_conn)) -> CatalogService:
    return CatalogService(sql.SqlJuegos(conn), sql.SqlTarifas(conn))


def get_qr() -> QRService:
    return QRService()


def usuario_actual(cred: HTTPAuthorizationCredentials | None = Depends(bearer),
                   s: Settings = Depends(get_settings), conn: Connection = Depends(get_conn)) -> Usuario:
    """El token solo identifica al usuario; su rol y su estado se leen SIEMPRE de la base.
    Así, cambiar un rol o desactivar a alguien surte efecto de inmediato."""
    if cred is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Falta el token de sesión")
    try:
        del_token = AuthService(None, s.jwt_secret).usuario_desde_token(cred.credentials)
    except CredencialesInvalidas as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc
    usuario = sql.SqlUsuarios(conn).por_id(del_token.id)
    if usuario is None or not usuario.activo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "La cuenta no existe o está desactivada")
    return usuario


def requiere(permiso: str):
    """Uso: Depends(requiere('vender')). El backend es quien realmente bloquea por rol."""
    def dependencia(usuario: Usuario = Depends(usuario_actual)) -> Usuario:
        if not can(usuario.rol, permiso):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permiso para esta operación")
        return usuario
    return dependencia
