"""Administración de juegos y tarifas por juego. OOP: aplica permisos y persiste; las reglas viven en app.core."""
from decimal import Decimal

from ..core import catalog_rules as reglas
from ..core.permissions import TARIFAS
from ..domain.entities import Juego, Tarifa, Usuario
from ..domain.errors import Conflicto, DatoInvalido, NoEncontrado, PermisoDenegado
from ..domain.repositories import JuegoRepository, TarifaRepository


class CatalogService:
    def __init__(self, juegos: JuegoRepository, tarifas: TarifaRepository):
        self._juegos, self._tarifas = juegos, tarifas

    # ------------------------------------------------------------ juegos
    def listar_juegos(self, actor: Usuario) -> list[Juego]:
        self._exigir(actor)
        return self._juegos.listar_todos()

    def crear_juego(self, actor: Usuario, nombre: str, precio_adulto: Decimal) -> Juego:
        """Crea el juego con sus 4 categorías iniciales (calculadas del precio del adulto); luego se pueden editar."""
        self._exigir(actor)
        nombre = nombre.strip()
        motivo = reglas.validar_nombre_juego(nombre) or reglas.validar_precio(precio_adulto)
        if motivo:
            raise DatoInvalido(motivo)
        if self._juegos.nombre_existe(nombre):
            raise Conflicto("Ya existe un juego con ese nombre")
        juego = self._juegos.crear(Juego(id=0, nombre=nombre, activo=True))
        for categoria, edad_min, edad_max, precio in reglas.tarifas_iniciales(precio_adulto):
            self._tarifas.crear(Tarifa(0, juego.id, categoria, edad_min, edad_max, precio, True))
        return juego

    def actualizar_juego(self, actor: Usuario, juego_id: int, nombre: str, activo: bool) -> Juego:
        self._exigir(actor)
        if self._juegos.por_id(juego_id) is None:
            raise NoEncontrado("El juego no existe")
        nombre = nombre.strip()
        motivo = reglas.validar_nombre_juego(nombre)
        if motivo:
            raise DatoInvalido(motivo)
        if self._juegos.nombre_existe(nombre, excluir_id=juego_id):
            raise Conflicto("Ya existe otro juego con ese nombre")
        juego = Juego(id=juego_id, nombre=nombre, activo=activo)
        self._juegos.actualizar(juego)
        return juego

    # ------------------------------------------------------------ tarifas de un juego
    def listar_tarifas(self, actor: Usuario, juego_id: int) -> list[Tarifa]:
        self._exigir(actor)
        if self._juegos.por_id(juego_id) is None:
            raise NoEncontrado("El juego no existe")
        return self._tarifas.listar_de_juego(juego_id)

    def crear_tarifa(self, actor: Usuario, juego_id: int, categoria: str, edad_min: int, edad_max: int,
                     precio: Decimal) -> Tarifa:
        self._exigir(actor)
        if self._juegos.por_id(juego_id) is None:
            raise NoEncontrado("El juego no existe")
        categoria = categoria.strip()
        self._validar(juego_id, None, categoria, edad_min, edad_max, precio, activa=True)
        return self._tarifas.crear(Tarifa(0, juego_id, categoria, edad_min, edad_max, precio, True))

    def actualizar_tarifa(self, actor: Usuario, tarifa_id: int, categoria: str, edad_min: int, edad_max: int,
                          precio: Decimal, activa: bool) -> Tarifa:
        self._exigir(actor)
        actual = self._tarifas.por_id(tarifa_id)
        if actual is None:
            raise NoEncontrado("La tarifa no existe")
        categoria = categoria.strip()
        self._validar(actual.juego_id, tarifa_id, categoria, edad_min, edad_max, precio, activa)
        editada = Tarifa(tarifa_id, actual.juego_id, categoria, edad_min, edad_max, precio, activa)
        self._tarifas.actualizar(editada)
        return editada

    # ------------------------------------------------------------ internos
    @staticmethod
    def _exigir(actor: Usuario) -> None:
        if not actor.tiene_permiso(TARIFAS):
            raise PermisoDenegado("El usuario no puede administrar juegos ni tarifas")

    def _validar(self, juego_id: int, tarifa_id: int | None, categoria: str, edad_min: int, edad_max: int,
                 precio: Decimal, activa: bool) -> None:
        motivo = reglas.validar_tarifa(categoria, edad_min, edad_max, precio)
        if motivo:
            raise DatoInvalido(motivo)
        if activa:
            existentes = [t.a_dato() for t in self._tarifas.listar_de_juego(juego_id)]
            choque = reglas.tarifa_en_conflicto(edad_min, edad_max, existentes, ignorar_id=tarifa_id)
            if choque:
                raise Conflicto(f"El rango {edad_min}-{edad_max} años se cruza con la tarifa «{choque.categoria}» "
                                f"({choque.edad_min}-{choque.edad_max}) de este juego")
