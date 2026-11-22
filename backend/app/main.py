from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Connection, text

from .api import routes_auth, routes_catalog, routes_dashboard, routes_tickets, routes_users
from .api.deps import get_conn, get_settings
from .core.pricing import EdadSinTarifa
from .domain.errors import Conflicto, DatoInvalido, NoEncontrado, PermisoDenegado


def crear_app() -> FastAPI:
    app = FastAPI(title="Pleyling Park - Gestión de entradas", version="0.1.0")
    app.add_middleware(CORSMiddleware, allow_origins=list(get_settings().cors_origins),
                       allow_methods=["*"], allow_headers=["*"])

    @app.exception_handler(PermisoDenegado)
    async def _403(_: Request, exc: PermisoDenegado):
        return JSONResponse({"detail": str(exc)}, status_code=403)

    @app.exception_handler(EdadSinTarifa)
    async def _422(_: Request, exc: EdadSinTarifa):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.exception_handler(DatoInvalido)
    async def _400(_: Request, exc: DatoInvalido):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @app.exception_handler(Conflicto)
    async def _409(_: Request, exc: Conflicto):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(NoEncontrado)
    async def _404(_: Request, exc: NoEncontrado):
        return JSONResponse({"detail": str(exc)}, status_code=404)

    for r in (routes_auth.router, routes_tickets.router, routes_catalog.router, routes_dashboard.router, routes_users.router):
        app.include_router(r)

    @app.get("/health", tags=["sistema"])
    def health():
        return {"estado": "ok"}

    @app.get("/health/db", tags=["sistema"])
    def health_db(conn: Connection = Depends(get_conn)):
        """Comprueba la conexión con la base de datos (útil para verificar Neon tras desplegar)."""
        conn.execute(text("SELECT 1"))
        return {"estado": "ok", "base_de_datos": "conectada"}

    return app


app = crear_app()
