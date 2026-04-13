"""Rutas de sincronizacion y estado."""

from fastapi import APIRouter, BackgroundTasks

from services.sync_engine import SyncEngine

router = APIRouter(prefix="/api", tags=["Sincronizacion"])


@router.get("/status")
async def get_status():
    """Retorna estado de la ultima sincronizacion."""
    engine = SyncEngine()
    return await engine.get_status()


@router.post("/sync/full")
async def full_sync(background_tasks: BackgroundTasks):
    """Fuerza sincronizacion completa en segundo plano."""
    engine = SyncEngine()
    background_tasks.add_task(engine.full_sync)
    return {"status": "iniciado", "message": "Sincronizacion completa en progreso"}
