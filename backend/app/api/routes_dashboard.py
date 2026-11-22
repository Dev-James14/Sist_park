from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query

from ..core.permissions import REPORTES
from ..domain.entities import Usuario
from ..services.dashboard_service import DashboardService
from .deps import get_dashboard, requiere
from .schemas import ResumenOut

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/resumen", response_model=ResumenOut)
def resumen(dias: int = Query(7, ge=1, le=90), usuario: Usuario = Depends(requiere(REPORTES)),
            svc: DashboardService = Depends(get_dashboard)):
    return svc.resumen(usuario, datetime.now(timezone.utc), dias)
