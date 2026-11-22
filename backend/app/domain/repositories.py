"""Interfaces de repositorio. Los servicios dependen de ESTAS clases, no de la base de datos."""
from abc import ABC, abstractmethod
from datetime import datetime

from ..core.metrics import ValidacionRegistro, VentaRegistro
from .entities import EntradaResumen, EscaneoReciente, Entrada, Juego, Tarifa, Usuario, Validacion, Venta


class TarifaRepository(ABC):
    @abstractmethod
    def listar_activas(self, juego_id: int | None = None) -> list[Tarifa]:
        """Tarifas activas (de todos los juegos, o solo del indicado)."""

    @abstractmethod
    def listar_de_juego(self, juego_id: int) -> list[Tarifa]:
        """Todas las tarifas de un juego, activas e inactivas."""

    @abstractmethod
    def por_id(self, tarifa_id: int) -> Tarifa | None: ...

    @abstractmethod
    def crear(self, tarifa: Tarifa) -> Tarifa: ...

    @abstractmethod
    def actualizar(self, tarifa: Tarifa) -> None: ...


class JuegoRepository(ABC):
    @abstractmethod
    def ids_activos(self) -> frozenset[int]: ...

    @abstractmethod
    def listar_activos(self) -> list[Juego]: ...

    @abstractmethod
    def listar_todos(self) -> list[Juego]: ...

    @abstractmethod
    def por_id(self, juego_id: int) -> Juego | None: ...

    @abstractmethod
    def crear(self, juego: Juego) -> Juego: ...

    @abstractmethod
    def actualizar(self, juego: Juego) -> None: ...

    @abstractmethod
    def nombre_existe(self, nombre: str, excluir_id: int | None = None) -> bool: ...


class UsuarioRepository(ABC):
    @abstractmethod
    def por_email(self, email: str) -> Usuario | None: ...

    @abstractmethod
    def por_id(self, usuario_id: int) -> Usuario | None: ...

    @abstractmethod
    def listar(self) -> list[Usuario]: ...

    @abstractmethod
    def crear(self, usuario: Usuario) -> Usuario: ...

    @abstractmethod
    def actualizar(self, usuario: Usuario) -> None: ...

    @abstractmethod
    def email_existe(self, email: str, excluir_id: int | None = None) -> bool: ...

    @abstractmethod
    def contar_admins_activos(self) -> int: ...

    @abstractmethod
    def cambiar_password(self, usuario_id: int, password_hash: str) -> None: ...


class VentaRepository(ABC):
    @abstractmethod
    def guardar(self, venta: Venta, ahora: datetime) -> Venta:
        """Guarda la venta, sus entradas y los juegos incluidos en UNA transacción."""


class EntradaRepository(ABC):
    @abstractmethod
    def obtener(self, entrada_id: str) -> Entrada | None: ...

    @abstractmethod
    def marcar_usada(self, entrada_id: str, ahora: datetime) -> bool:
        """Atómico: True solo si estaba 'activa' y vigente (uso único)."""

    @abstractmethod
    def anular(self, entrada_id: str) -> bool: ...

    @abstractmethod
    def buscar(self, codigo: str, limite: int) -> list[EntradaResumen]:
        """Entradas cuyo código corto empieza con `codigo` (vacío = las más recientes)."""


class ValidacionRepository(ABC):
    @abstractmethod
    def registrar(self, validacion: Validacion, ahora: datetime) -> None: ...

    @abstractmethod
    def recientes(self, operador_id: int, limite: int) -> list[EscaneoReciente]:
        """Últimos escaneos del operador, del más nuevo al más antiguo."""


class ReporteRepository(ABC):
    @abstractmethod
    def ventas(self, desde: datetime, hasta: datetime) -> list[VentaRegistro]: ...

    @abstractmethod
    def validaciones(self, desde: datetime, hasta: datetime) -> list[ValidacionRegistro]: ...
