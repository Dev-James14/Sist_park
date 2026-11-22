"""Entrada de PRODUCCIÓN: una sola aplicación que sirve
   - la API en  /api   (docs en /api/docs)
   - el frontend compilado (React) en  /
Así hay un solo servicio, un solo dominio con HTTPS (necesario para la cámara) y no hace falta CORS.

Local (desarrollo) se sigue usando  app.main:app  (solo la API) + el servidor de Vite.
"""
import os
from pathlib import Path

from fastapi import FastAPI
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.staticfiles import StaticFiles

from .main import crear_app


class AplicacionWeb(StaticFiles):
    """Sirve el frontend compilado. Una ruta desconocida (/taquilla, /usuarios...) devuelve index.html:
    el enrutador de React decide qué pantalla mostrar."""

    async def get_response(self, path, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return await super().get_response("index.html", scope)
            raise


def crear_app_web() -> FastAPI:
    raiz = FastAPI(title="Pleyling Park", docs_url=None, redoc_url=None, openapi_url=None)
    raiz.mount("/api", crear_app())
    carpeta = Path(os.environ.get("STATIC_DIR", "static"))
    if carpeta.is_dir():
        raiz.mount("/", AplicacionWeb(directory=carpeta, html=True), name="web")
    return raiz


app = crear_app_web()
