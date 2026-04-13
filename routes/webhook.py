"""Rutas para webhooks de Pipedrive."""

import logging
from fastapi import APIRouter, Request

from services.sync_engine import SyncEngine

router = APIRouter(prefix="/webhook", tags=["Webhooks"])
logger = logging.getLogger(__name__)


@router.post("/pipedrive")
async def pipedrive_webhook(request: Request):
    """Recibe eventos de Pipedrive (deal.added, deal.updated)."""
    try:
        payload = await request.json()
    except Exception:
        return {"status": "error", "message": "Payload invalido"}

    event = payload.get("event", "")
    current = payload.get("current", {})

    if not current:
        return {"status": "ignored", "message": "Sin datos en current"}

    if event not in ("added.deal", "updated.deal"):
        return {"status": "ignored", "message": f"Evento no soportado: {event}"}

    logger.info(f"Webhook Pipedrive: {event} - Deal ID: {current.get('id')}")

    engine = SyncEngine()
    try:
        await engine.sync_deal_to_sheet(current)
        return {"status": "ok", "deal_id": current.get("id")}
    except Exception as e:
        logger.error(f"Error procesando webhook: {e}")
        return {"status": "error", "message": str(e)}
