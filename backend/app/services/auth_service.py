"""Autenticación: hash de contraseñas (bcrypt) y token de sesión (JWT)."""
from datetime import datetime, timedelta, timezone

from ..domain.entities import Usuario, usuario_desde_rol
from ..domain.repositories import UsuarioRepository


class CredencialesInvalidas(Exception):
    pass


class AuthService:
    def __init__(self, usuarios: UsuarioRepository, jwt_secret: str, minutos_token: int = 480):
        self._usuarios, self._secret, self._minutos = usuarios, jwt_secret, minutos_token

    # --- contraseñas ---
    @staticmethod
    def hashear(password: str) -> str:
        import bcrypt
        return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

    @staticmethod
    def verificar_password(password: str, password_hash: str) -> bool:
        import bcrypt
        try:
            return bcrypt.checkpw(password.encode(), password_hash.encode())
        except ValueError:
            return False

    # --- sesión ---
    def login(self, email: str, password: str) -> tuple[Usuario, str]:
        usuario = self._usuarios.por_email(email)
        if usuario is None or not usuario.activo or not self.verificar_password(password, usuario.password_hash):
            raise CredencialesInvalidas("Correo o contraseña incorrectos")
        return usuario, self.crear_token(usuario)

    def crear_token(self, usuario: Usuario) -> str:
        import jwt
        exp = datetime.now(timezone.utc) + timedelta(minutes=self._minutos)
        return jwt.encode({"sub": str(usuario.id), "nombre": usuario.nombre, "email": usuario.email,
                           "rol": usuario.rol, "exp": exp}, self._secret, algorithm="HS256")

    def usuario_desde_token(self, token: str) -> Usuario:
        import jwt
        try:
            c = jwt.decode(token, self._secret, algorithms=["HS256"])
        except jwt.PyJWTError as exc:
            raise CredencialesInvalidas("Token inválido o vencido") from exc
        return usuario_desde_rol(c["rol"], id=int(c["sub"]), nombre=c["nombre"], email=c["email"])
