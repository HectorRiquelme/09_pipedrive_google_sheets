"""Panel de administracion con Jinja2."""

import json
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from config import BASE_DIR, FIELD_MAPPING_PATH, load_field_mapping
from database import get_db
from services.sync_engine import SyncEngine

router = APIRouter(prefix="/admin", tags=["Admin"])
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@router.get("", response_class=HTMLResponse)
async def dashboard(request: Request):
    engine = SyncEngine()
    status = await engine.get_status()
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "status": status,
    })


@router.get("/logs", response_class=HTMLResponse)
async def logs(request: Request):
    db = await get_db()
    try:
        cursor = await db.execute(
            "SELECT * FROM sync_log ORDER BY timestamp DESC LIMIT 100"
        )
        logs = await cursor.fetchall()
        return templates.TemplateResponse("logs.html", {
            "request": request,
            "logs": logs,
        })
    finally:
        await db.close()


@router.get("/config", response_class=HTMLResponse)
async def config_page(request: Request):
    mapping = load_field_mapping()
    return templates.TemplateResponse("config.html", {
        "request": request,
        "mappings": mapping["mappings"],
    })


@router.post("/config/update")
async def update_config(request: Request):
    form_data = await request.form()
    mapping = load_field_mapping()
    updated = []

    for m in mapping["mappings"]:
        field = m["pipedrive_field"]
        header = form_data.get(f"header_{field}", m["sheet_header"])
        column = form_data.get(f"column_{field}", m["sheet_column"])
        read_only = form_data.get(f"readonly_{field}") == "on"
        updated.append({
            "pipedrive_field": field,
            "sheet_column": column,
            "sheet_header": header,
            "type": m.get("type", "string"),
            "read_only": read_only,
        })

    with open(FIELD_MAPPING_PATH, "w", encoding="utf-8") as f:
        json.dump({"mappings": updated}, f, indent=2, ensure_ascii=False)

    return RedirectResponse(url="/admin/config", status_code=303)
