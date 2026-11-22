"""Configuración desde variables de entorno (nunca se escriben secretos en el código)."""
import os
from dataclasses import dataclass


def _requerida(nombre: str) -> str:
    valor = os.environ.get(nombre)
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno {nombre} (revisa el archivo .env)")
    return valor


@dataclass(frozen=True)
class Settings:
    database_url: str
    qr_secret: bytes
    jwt_secret: str
    jwt_minutos: int
    cors_origins: tuple[str, ...]


def cargar_settings() -> Settings:
    url = _requerida("DATABASE_URL")
    # SQLAlchemy usa psycopg 3 con el prefijo postgresql+psycopg://
    url = url.replace("postgresql://", "postgresql+psycopg://", 1) if url.startswith("postgresql://") else url
    return Settings(
        database_url=url,
        qr_secret=_requerida("QR_SECRET").encode(),
        jwt_secret=_requerida("JWT_SECRET"),
        jwt_minutos=int(os.environ.get("JWT_MINUTOS", "480")),
        cors_origins=tuple(o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()),
    )
