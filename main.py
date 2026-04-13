"""
Servicio de sincronizacion bidireccional Pipedrive CRM <-> Google Sheets.
Autor: Hector Riquelme
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import BASE_DIR, SYNC_INTERVAL_MINUTES
from database import init_db
from routes.auth import router as auth_router
from routes.webhook import router as webhook_router
from routes.sync import router as sync_router
from routes.admin import router as admin_router
from services.sync_engine import SyncEngine

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def polling_task():
    """Tarea de polling que revisa Google Sheets cada N minutos."""
    engine = SyncEngine()
    while True:
        await asyncio.sleep(SYNC_INTERVAL_MINUTES * 60)
        try:
            logger.info("Polling: revisando cambios en Google Sheets...")
            await engine.sync_sheet_to_pipedrive()
            logger.info("Polling: revision completada")
        except Exception as e:
            logger.error(f"Polling: error - {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Base de datos inicializada")
    task = asyncio.create_task(polling_task())
    logger.info(f"Polling configurado cada {SYNC_INTERVAL_MINUTES} minutos")
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Sync Pipedrive - Google Sheets",
    description="Sincronizacion bidireccional entre Pipedrive CRM y Google Sheets",
    version="1.0.0",
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

app.include_router(auth_router)
app.include_router(webhook_router)
app.include_router(sync_router)
app.include_router(admin_router)


@app.get("/")
async def root():
    return {"servicio": "Sync Pipedrive - Google Sheets", "version": "1.0.0", "docs": "/docs"}
