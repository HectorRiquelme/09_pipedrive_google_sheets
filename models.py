"""Modelos Pydantic para validacion."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class SyncStateRow(BaseModel):
    deal_id: int
    sheet_row: int
    last_modified_pipedrive: Optional[str] = None
    last_modified_sheet: Optional[str] = None
    hash_data: Optional[str] = None


class SyncLogEntry(BaseModel):
    id: Optional[int] = None
    direction: str
    deal_id: Optional[int] = None
    action: str
    status: str
    error: Optional[str] = None
    timestamp: Optional[datetime] = None


class PipedriveWebhookPayload(BaseModel):
    v: Optional[int] = None
    matches_filters: Optional[dict] = None
    meta: Optional[dict] = None
    current: Optional[dict] = None
    previous: Optional[dict] = None
    event: Optional[str] = None


class FieldMappingItem(BaseModel):
    pipedrive_field: str
    sheet_column: str
    sheet_header: str
    type: str = "string"
    read_only: bool = False


class StatusResponse(BaseModel):
    google_conectado: bool
    ultima_sincronizacion: Optional[str] = None
    total_deals_sincronizados: int = 0
    errores_recientes: list = []
