from fastapi import APIRouter, Depends, HTTPException, status

from ..domain.entities import Usuario
from ..services.auth_service import AuthService, CredencialesInvalidas
from .deps import get_auth, usuario_actual
from .schemas import LoginIn, TokenOut, UsuarioOut, usuario_a_out

router = APIRouter(prefix="/auth", tags=["auth"])


def _out(u: Usuario) -> UsuarioOut:
    return usuario_a_out(u)


@router.post("/login", response_model=TokenOut)
def login(datos: LoginIn, auth: AuthService = Depends(get_auth)):
    try:
        usuario, token = auth.login(datos.email, datos.password)
    except CredencialesInvalidas as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, str(exc)) from exc
    return TokenOut(access_token=token, usuario=_out(usuario))


@router.get("/me", response_model=UsuarioOut)
def me(usuario: Usuario = Depends(usuario_actual)):
    return _out(usuario)
