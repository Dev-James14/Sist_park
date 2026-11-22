"""Administración de usuarios y roles (solo el rol con permiso 'usuarios')."""
from fastapi import APIRouter, Depends

from ..core.permissions import PERMISOS, USUARIOS
from ..domain.entities import Usuario
from ..services.user_service import UserService
from .deps import get_users, requiere
from .schemas import PasswordIn, RolOut, UsuarioIn, UsuarioOut, UsuarioUpdate, usuario_a_out

router = APIRouter(tags=["usuarios"])


@router.get("/usuarios", response_model=list[UsuarioOut])
def listar(admin: Usuario = Depends(requiere(USUARIOS)), svc: UserService = Depends(get_users)):
    return [usuario_a_out(u) for u in svc.listar(admin)]


@router.post("/usuarios", response_model=UsuarioOut, status_code=201)
def crear(datos: UsuarioIn, admin: Usuario = Depends(requiere(USUARIOS)), svc: UserService = Depends(get_users)):
    return usuario_a_out(svc.crear(admin, nombre=datos.nombre, email=datos.email, password=datos.password,
                                   rol=datos.rol, puesto=datos.puesto, juego_asignado_id=datos.juego_asignado_id))


@router.put("/usuarios/{usuario_id}", response_model=UsuarioOut)
def actualizar(usuario_id: int, datos: UsuarioUpdate, admin: Usuario = Depends(requiere(USUARIOS)),
               svc: UserService = Depends(get_users)):
    return usuario_a_out(svc.actualizar(admin, usuario_id, nombre=datos.nombre, email=datos.email, rol=datos.rol,
                                        activo=datos.activo, puesto=datos.puesto,
                                        juego_asignado_id=datos.juego_asignado_id))


@router.post("/usuarios/{usuario_id}/password")
def cambiar_password(usuario_id: int, datos: PasswordIn, admin: Usuario = Depends(requiere(USUARIOS)),
                     svc: UserService = Depends(get_users)):
    svc.cambiar_password(admin, usuario_id, datos.password)
    return {"ok": True}


@router.get("/roles", response_model=list[RolOut])
def roles(_: Usuario = Depends(requiere(USUARIOS))):
    """Roles del sistema y sus permisos (de solo lectura: viven en app/core/permissions.py)."""
    return [RolOut(nombre=n, permisos=sorted(p)) for n, p in PERMISOS.items()]
