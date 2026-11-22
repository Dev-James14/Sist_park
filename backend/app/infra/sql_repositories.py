"""Implementaciones SQL de los repositorios (SQLAlchemy Core + SQL explícito).
OOP: cada clase recibe la conexión de la petición actual."""
from datetime import datetime
from uuid import UUID

from sqlalchemy import Connection, text

from ..core.metrics import ValidacionRegistro, VentaRegistro
from ..domain import repositories as repo
from ..domain.entities import (Entrada, EntradaResumen, EscaneoReciente, Juego, Tarifa, Usuario, Validacion, Venta,
                               usuario_desde_rol)


def _uuid_valido(valor: str) -> str | None:
    try:
        return str(UUID(valor))
    except ValueError:
        return None


class SqlTarifas(repo.TarifaRepository):
    _SELECT = "SELECT id, juego_id, categoria, edad_min, edad_max, precio, activa FROM tarifas "

    def __init__(self, conn: Connection): self.conn = conn

    def listar_activas(self, juego_id: int | None = None) -> list[Tarifa]:
        filas = self.conn.execute(text(
            self._SELECT + "WHERE activa AND (CAST(:j AS int) IS NULL OR juego_id = :j) ORDER BY juego_id, edad_min"),
            {"j": juego_id})
        return [Tarifa(*f) for f in filas]

    def listar_de_juego(self, juego_id: int) -> list[Tarifa]:
        filas = self.conn.execute(text(self._SELECT + "WHERE juego_id = :j ORDER BY edad_min, id"), {"j": juego_id})
        return [Tarifa(*f) for f in filas]

    def por_id(self, tarifa_id: int) -> Tarifa | None:
        f = self.conn.execute(text(self._SELECT + "WHERE id = :id"), {"id": tarifa_id}).first()
        return Tarifa(*f) if f else None

    def crear(self, t: Tarifa) -> Tarifa:
        t.id = self.conn.execute(text(
            "INSERT INTO tarifas (juego_id, categoria, edad_min, edad_max, precio, activa) "
            "VALUES (:j, :c, :mn, :mx, :p, :a) RETURNING id"),
            {"j": t.juego_id, "c": t.categoria, "mn": t.edad_min, "mx": t.edad_max, "p": t.precio, "a": t.activa}).scalar_one()
        return t

    def actualizar(self, t: Tarifa) -> None:
        self.conn.execute(text(
            "UPDATE tarifas SET categoria = :c, edad_min = :mn, edad_max = :mx, precio = :p, activa = :a WHERE id = :id"),
            {"c": t.categoria, "mn": t.edad_min, "mx": t.edad_max, "p": t.precio, "a": t.activa, "id": t.id})


class SqlJuegos(repo.JuegoRepository):
    def __init__(self, conn: Connection): self.conn = conn

    def ids_activos(self) -> frozenset[int]:
        return frozenset(f[0] for f in self.conn.execute(text("SELECT id FROM juegos WHERE activo")))

    def listar_activos(self) -> list[Juego]:
        return [Juego(*f) for f in self.conn.execute(text("SELECT id, nombre, activo FROM juegos WHERE activo ORDER BY id"))]

    def listar_todos(self) -> list[Juego]:
        return [Juego(*f) for f in self.conn.execute(text("SELECT id, nombre, activo FROM juegos ORDER BY id"))]

    def por_id(self, juego_id: int) -> Juego | None:
        f = self.conn.execute(text("SELECT id, nombre, activo FROM juegos WHERE id = :id"), {"id": juego_id}).first()
        return Juego(*f) if f else None

    def crear(self, juego: Juego) -> Juego:
        juego.id = self.conn.execute(text("INSERT INTO juegos (nombre, activo) VALUES (:n, :a) RETURNING id"),
                                     {"n": juego.nombre, "a": juego.activo}).scalar_one()
        return juego

    def actualizar(self, juego: Juego) -> None:
        self.conn.execute(text("UPDATE juegos SET nombre = :n, activo = :a WHERE id = :id"),
                          {"n": juego.nombre, "a": juego.activo, "id": juego.id})

    def nombre_existe(self, nombre: str, excluir_id: int | None = None) -> bool:
        fila = self.conn.execute(text(
            "SELECT 1 FROM juegos WHERE lower(nombre) = lower(:n) AND (CAST(:x AS int) IS NULL OR id <> :x)"),
            {"n": nombre, "x": excluir_id}).first()
        return fila is not None


class SqlUsuarios(repo.UsuarioRepository):
    _SELECT = ("SELECT u.id, u.nombre, u.email, u.password_hash, u.activo, r.nombre AS rol, u.puesto, u.juego_asignado_id "
               "FROM usuarios u JOIN roles r ON r.id = u.rol_id ")

    def __init__(self, conn: Connection): self.conn = conn

    @staticmethod
    def _a_entidad(f) -> Usuario:
        extra = {"puesto": f.puesto} if f.rol == "taquillero" else {"juego_asignado_id": f.juego_asignado_id} if f.rol == "operador" else {}
        return usuario_desde_rol(f.rol, id=f.id, nombre=f.nombre, email=f.email,
                                 password_hash=f.password_hash, activo=f.activo, **extra)

    def por_email(self, email: str) -> Usuario | None:
        f = self.conn.execute(text(self._SELECT + "WHERE lower(u.email) = lower(:e)"), {"e": email}).first()
        return self._a_entidad(f) if f else None

    def por_id(self, usuario_id: int) -> Usuario | None:
        f = self.conn.execute(text(self._SELECT + "WHERE u.id = :id"), {"id": usuario_id}).first()
        return self._a_entidad(f) if f else None

    def listar(self) -> list[Usuario]:
        return [self._a_entidad(f) for f in self.conn.execute(text(self._SELECT + "ORDER BY u.id"))]

    def crear(self, usuario: Usuario) -> Usuario:
        fila = self.conn.execute(text(
            "INSERT INTO usuarios (nombre, email, password_hash, rol_id, puesto, juego_asignado_id, activo) "
            "VALUES (:n, :e, :h, (SELECT id FROM roles WHERE nombre = :rol), :p, :j, :a) RETURNING id"),
            self._params(usuario)).one()
        usuario.id = fila.id
        return usuario

    def actualizar(self, usuario: Usuario) -> None:
        self.conn.execute(text(
            "UPDATE usuarios SET nombre = :n, email = :e, rol_id = (SELECT id FROM roles WHERE nombre = :rol), "
            "puesto = :p, juego_asignado_id = :j, activo = :a WHERE id = :id"),
            {**self._params(usuario), "id": usuario.id})

    @staticmethod
    def _params(u: Usuario) -> dict:
        return {"n": u.nombre, "e": u.email, "h": u.password_hash, "rol": u.rol, "a": u.activo,
                "p": getattr(u, "puesto", None), "j": getattr(u, "juego_asignado_id", None)}

    def email_existe(self, email: str, excluir_id: int | None = None) -> bool:
        fila = self.conn.execute(text(
            "SELECT 1 FROM usuarios WHERE lower(email) = lower(:e) AND (CAST(:x AS int) IS NULL OR id <> :x)"),
            {"e": email, "x": excluir_id}).first()
        return fila is not None

    def contar_admins_activos(self) -> int:
        return self.conn.execute(text(
            "SELECT COUNT(*) FROM usuarios u JOIN roles r ON r.id = u.rol_id WHERE r.nombre = 'admin' AND u.activo")).scalar_one()

    def cambiar_password(self, usuario_id: int, password_hash: str) -> None:
        self.conn.execute(text("UPDATE usuarios SET password_hash = :h WHERE id = :id"), {"h": password_hash, "id": usuario_id})


class SqlVentas(repo.VentaRepository):
    def __init__(self, conn: Connection): self.conn = conn

    def guardar(self, venta: Venta, ahora: datetime) -> Venta:
        fila = self.conn.execute(text(
            "INSERT INTO ventas (taquillero_id, metodo_pago, total, creada_en) "
            "VALUES (:t, :m, :total, :ahora) RETURNING id, creada_en"),
            {"t": venta.taquillero_id, "m": venta.metodo_pago, "total": venta.total, "ahora": ahora}).one()
        venta.id, venta.creada_en = fila.id, fila.creada_en

        self.conn.execute(text(
            "INSERT INTO entradas (id, venta_id, juego_id, tarifa_id, edad_visitante, precio_pagado, valido_hasta, creada_en) "
            "VALUES (CAST(:id AS uuid), :venta, :juego, :tarifa, :edad, :precio, :hasta, :ahora)"),
            [{"id": e.id, "venta": venta.id, "juego": e.juego_id, "tarifa": e.tarifa_id, "edad": e.edad_visitante,
              "precio": e.precio_pagado, "hasta": e.valido_hasta, "ahora": ahora} for e in venta.entradas])
        for e in venta.entradas:
            e.venta_id = venta.id
        return venta


class SqlEntradas(repo.EntradaRepository):
    def __init__(self, conn: Connection): self.conn = conn

    def obtener(self, entrada_id: str) -> Entrada | None:
        eid = _uuid_valido(entrada_id)
        if eid is None:
            return None
        f = self.conn.execute(text(
            "SELECT e.id, e.venta_id, e.tarifa_id, e.juego_id, e.edad_visitante, e.precio_pagado, e.valido_hasta, "
            "       e.estado, e.usada_en, t.categoria, j.nombre AS juego "
            "FROM entradas e JOIN tarifas t ON t.id = e.tarifa_id JOIN juegos j ON j.id = e.juego_id "
            "WHERE e.id = CAST(:id AS uuid)"), {"id": eid}).first()
        if f is None:
            return None
        return Entrada(id=str(f.id), venta_id=f.venta_id, tarifa_id=f.tarifa_id, juego_id=f.juego_id,
                       edad_visitante=f.edad_visitante, precio_pagado=f.precio_pagado, valido_hasta=f.valido_hasta,
                       estado=f.estado, usada_en=f.usada_en, categoria=f.categoria, juego_nombre=f.juego)

    def marcar_usada(self, entrada_id: str, ahora: datetime) -> bool:
        """UPDATE condicional: dos escaneos simultáneos no pueden aceptar la misma entrada."""
        fila = self.conn.execute(text(
            "UPDATE entradas SET estado = 'usada', usada_en = :ahora "
            "WHERE id = CAST(:id AS uuid) AND estado = 'activa' AND valido_hasta >= :ahora RETURNING id"),
            {"id": entrada_id, "ahora": ahora}).first()
        return fila is not None

    def anular(self, entrada_id: str) -> bool:
        eid = _uuid_valido(entrada_id)
        if eid is None:
            return False
        fila = self.conn.execute(text(
            "UPDATE entradas SET estado = 'anulada' WHERE id = CAST(:id AS uuid) AND estado = 'activa' RETURNING id"),
            {"id": eid}).first()
        return fila is not None

    def buscar(self, codigo: str, limite: int) -> list[EntradaResumen]:
        filas = self.conn.execute(text(
            "SELECT e.id, j.nombre AS juego, t.categoria, e.edad_visitante, e.precio_pagado, e.estado, "
            "       e.creada_en, e.usada_en, u.nombre AS taquillero "
            "FROM entradas e JOIN tarifas t ON t.id = e.tarifa_id JOIN juegos j ON j.id = e.juego_id "
            "JOIN ventas v ON v.id = e.venta_id JOIN usuarios u ON u.id = v.taquillero_id "
            "WHERE :c = '' OR upper(replace(CAST(e.id AS text), '-', '')) LIKE upper(:c) || '%' "
            "ORDER BY e.creada_en DESC LIMIT :n"), {"c": codigo, "n": limite})
        return [EntradaResumen(str(f.id), f.juego, f.categoria, f.edad_visitante, f.precio_pagado, f.estado,
                               f.creada_en, f.usada_en, f.taquillero) for f in filas]


class SqlValidaciones(repo.ValidacionRepository):
    def __init__(self, conn: Connection): self.conn = conn

    def registrar(self, v: Validacion, ahora: datetime) -> None:
        self.conn.execute(text(
            "INSERT INTO validaciones (entrada_id, juego_id, operador_id, resultado, motivo, validada_en) "
            "VALUES (CAST(:e AS uuid), :j, :o, :r, :m, :ahora)"),
            {"e": v.entrada_id, "j": v.juego_id, "o": v.operador_id, "r": v.resultado, "m": v.motivo, "ahora": ahora})

    def recientes(self, operador_id: int, limite: int) -> list[EscaneoReciente]:
        filas = self.conn.execute(text(
            "SELECT va.resultado, va.motivo, va.entrada_id, j.nombre AS juego, t.categoria, e.edad_visitante, va.validada_en "
            "FROM validaciones va JOIN juegos j ON j.id = va.juego_id "
            "LEFT JOIN entradas e ON e.id = va.entrada_id LEFT JOIN tarifas t ON t.id = e.tarifa_id "
            "WHERE va.operador_id = :op ORDER BY va.validada_en DESC, va.id DESC LIMIT :n"), {"op": operador_id, "n": limite})
        return [EscaneoReciente(f.resultado, f.motivo, str(f.entrada_id) if f.entrada_id else None, f.juego,
                                f.categoria, f.edad_visitante, f.validada_en) for f in filas]


class SqlReportes(repo.ReporteRepository):
    def __init__(self, conn: Connection): self.conn = conn

    def ventas(self, desde: datetime, hasta: datetime) -> list[VentaRegistro]:
        filas = self.conn.execute(text(
            "SELECT v.creada_en, t.categoria, e.precio_pagado, u.nombre, j.nombre "
            "FROM entradas e JOIN ventas v ON v.id = e.venta_id JOIN tarifas t ON t.id = e.tarifa_id "
            "JOIN usuarios u ON u.id = v.taquillero_id JOIN juegos j ON j.id = e.juego_id "
            "WHERE v.creada_en >= :d AND v.creada_en < :h AND e.estado <> 'anulada'"), {"d": desde, "h": hasta})
        return [VentaRegistro(*f) for f in filas]

    def validaciones(self, desde: datetime, hasta: datetime) -> list[ValidacionRegistro]:
        filas = self.conn.execute(text(
            "SELECT va.validada_en, j.nombre, va.resultado FROM validaciones va JOIN juegos j ON j.id = va.juego_id "
            "WHERE va.validada_en >= :d AND va.validada_en < :h"), {"d": desde, "h": hasta})
        return [ValidacionRegistro(*f) for f in filas]
