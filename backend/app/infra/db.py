"""Conexión a PostgreSQL (local con Docker o Neon)."""
from collections.abc import Iterator

from sqlalchemy import Connection, Engine, create_engine


def crear_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,          # Neon suspende el cómputo tras unos minutos sin uso: evita conexiones muertas
        pool_size=5,
        max_overflow=5,
        pool_recycle=300,            # renueva conexiones viejas (el pooler de Neon puede cerrarlas)
        connect_args={
            "connect_timeout": 30,   # la primera conexión tras una suspensión de Neon tarda unos segundos
            "prepare_threshold": None,   # sin sentencias preparadas: compatible con el pooler (PgBouncer) de Neon
        },
    )


def conexion_por_peticion(engine: Engine) -> Iterator[Connection]:
    """Una transacción por petición HTTP: si algo falla, se hace rollback completo."""
    with engine.begin() as conn:
        yield conn
