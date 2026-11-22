"""Indicadores del dashboard. OOP: lee datos; las agregaciones son funciones puras de app.core."""
from datetime import datetime, timedelta

from ..core import metrics
from ..core.permissions import REPORTES
from ..domain.entities import Usuario
from ..domain.errors import PermisoDenegado
from ..domain.repositories import ReporteRepository


class DashboardService:
    def __init__(self, reportes: ReporteRepository):
        self._reportes = reportes

    def resumen(self, usuario: Usuario, ahora: datetime, dias: int = 7) -> dict:
        if not usuario.tiene_permiso(REPORTES):
            raise PermisoDenegado("El usuario no puede ver reportes")
        desde = ahora - timedelta(days=dias)
        ventas = self._reportes.ventas(desde, ahora)
        validaciones = self._reportes.validaciones(desde, ahora)
        return {
            "total_ingresos": sum((v.precio for v in ventas), start=0),
            "entradas_vendidas": len(ventas),
            "ingresos_por_dia": metrics.ingresos_por_dia(ventas),
            "ventas_por_categoria": metrics.ventas_por_categoria(ventas),
            "ingresos_por_taquillero": metrics.ingresos_por_taquillero(ventas),
            "ingresos_por_juego": metrics.ingresos_por_juego(ventas),
            "afluencia_por_hora": metrics.afluencia_por_hora(validaciones),
        }
