"""Administración de usuarios y roles. OOP: aplica permisos y persiste; las reglas viven en app.core."""
from typing import Callable

from ..core import user_rules as reglas
from ..core.permissions import USUARIOS
from ..domain.entities import Usuario, usuario_desde_rol
from ..domain.errors import Conflicto, DatoInvalido, NoEncontrado, PermisoDenegado
from ..domain.repositories import JuegoRepository, UsuarioRepository
from .auth_service import AuthService


class UserService:
    def __init__(self, usuarios: UsuarioRepository, juegos: JuegoRepository,
                 hasher: Callable[[str], str] = AuthService.hashear):
        self._usuarios, self._juegos, self._hasher = usuarios, juegos, hasher

    # ------------------------------------------------------------ consultas
    def listar(self, actor: Usuario) -> list[Usuario]:
        self._exigir(actor)
        return self._usuarios.listar()

    # ------------------------------------------------------------ crear
    def crear(self, actor: Usuario, *, nombre: str, email: str, password: str, rol: str,
              puesto: str | None = None, juego_asignado_id: int | None = None) -> Usuario:
        self._exigir(actor)
        nombre, email = nombre.strip(), reglas.normalizar_email(email)
        motivo = reglas.validar_usuario(nombre, email, rol, juego_asignado_id) or reglas.validar_password(password)
        if motivo:
            raise DatoInvalido(motivo)
        puesto, juego = reglas.campos_segun_rol(rol, puesto, juego_asignado_id)
        self._validar_juego(juego, actual=None)
        if self._usuarios.email_existe(email):
            raise Conflicto("Ya existe un usuario con ese correo")
        nuevo = self._construir(rol, puesto, juego, nombre=nombre, email=email,
                                password_hash=self._hasher(password), activo=True)
        return self._usuarios.crear(nuevo)

    # ------------------------------------------------------------ editar (datos, rol, estado)
    def actualizar(self, actor: Usuario, usuario_id: int, *, nombre: str, email: str, rol: str, activo: bool,
                   puesto: str | None = None, juego_asignado_id: int | None = None) -> Usuario:
        self._exigir(actor)
        actual = self._usuarios.por_id(usuario_id)
        if actual is None:
            raise NoEncontrado("El usuario no existe")
        nombre, email = nombre.strip(), reglas.normalizar_email(email)
        motivo = reglas.validar_usuario(nombre, email, rol, juego_asignado_id)
        if motivo:
            raise DatoInvalido(motivo)
        puesto, juego = reglas.campos_segun_rol(rol, puesto, juego_asignado_id)
        self._validar_juego(juego, actual=getattr(actual, "juego_asignado_id", None))
        if self._usuarios.email_existe(email, excluir_id=usuario_id):
            raise Conflicto("Ya existe otro usuario con ese correo")
        proteccion = reglas.proteger_administracion(actor.id, usuario_id, actual.rol, actual.activo, rol, activo,
                                                    self._usuarios.contar_admins_activos())
        if proteccion:
            raise DatoInvalido(proteccion)
        editado = self._construir(rol, puesto, juego, id=usuario_id, nombre=nombre, email=email,
                                  password_hash=actual.password_hash, activo=activo)
        self._usuarios.actualizar(editado)
        return editado

    # ------------------------------------------------------------ contraseña
    def cambiar_password(self, actor: Usuario, usuario_id: int, nueva: str) -> None:
        self._exigir(actor)
        motivo = reglas.validar_password(nueva)
        if motivo:
            raise DatoInvalido(motivo)
        if self._usuarios.por_id(usuario_id) is None:
            raise NoEncontrado("El usuario no existe")
        self._usuarios.cambiar_password(usuario_id, self._hasher(nueva))

    # ------------------------------------------------------------ internos
    @staticmethod
    def _exigir(actor: Usuario) -> None:
        if not actor.tiene_permiso(USUARIOS):
            raise PermisoDenegado("El usuario no puede administrar usuarios")

    def _validar_juego(self, juego: int | None, actual: int | None) -> None:
        if juego is not None and juego != actual and juego not in self._juegos.ids_activos():
            raise DatoInvalido("El juego asignado no existe o está inactivo")

    @staticmethod
    def _construir(rol: str, puesto: str | None, juego: int | None, **datos) -> Usuario:
        extra = {"puesto": puesto} if rol == "taquillero" else {"juego_asignado_id": juego} if rol == "operador" else {}
        return usuario_desde_rol(rol, **datos, **extra)
