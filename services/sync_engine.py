"""Motor de sincronizacion bidireccional Pipedrive <-> Google Sheets."""

import hashlib
import json
import logging
from datetime import datetime
from typing import Optional

from config import load_field_mapping
from database import get_db
from services.pipedrive import PipedriveService
from services.google_sheets import GoogleSheetsService

logger = logging.getLogger(__name__)


def _hash_row(values: list) -> str:
    return hashlib.md5(json.dumps(values, default=str).encode()).hexdigest()


def _row_to_dict(row: list, mappings: list) -> dict:
    """Convierte fila de sheet a dict usando el mapeo."""
    result = {}
    for i, m in enumerate(mappings):
        result[m["pipedrive_field"]] = row[i] if i < len(row) else ""
    return result


def _deal_to_row(deal_data: dict, mappings: list) -> list:
    """Convierte datos de deal a fila para sheet."""
    row = []
    for m in mappings:
        val = deal_data.get(m["pipedrive_field"], "")
        row.append(str(val) if val is not None else "")
    return row


class SyncEngine:

    def __init__(self):
        self.pipedrive = PipedriveService()
        self.sheets = GoogleSheetsService()

    async def _log(self, direction: str, deal_id: Optional[int], action: str, status: str, error: str = None):
        db = await get_db()
        try:
            await db.execute(
                "INSERT INTO sync_log (direction, deal_id, action, status, error) VALUES (?, ?, ?, ?, ?)",
                (direction, deal_id, action, status, error),
            )
            await db.commit()
        finally:
            await db.close()

    async def sync_deal_to_sheet(self, deal: dict):
        """Sincroniza un deal de Pipedrive hacia Google Sheets."""
        mapping = load_field_mapping()
        mappings = mapping["mappings"]
        headers = [m["sheet_header"] for m in mappings]

        await self.sheets.ensure_headers(headers)
        deal_data = self.pipedrive.extract_deal_data(deal, mappings)
        row_values = _deal_to_row(deal_data, mappings)
        deal_id = deal.get("id")
        now = datetime.utcnow().isoformat()

        db = await get_db()
        try:
            cursor = await db.execute("SELECT * FROM sync_state WHERE deal_id = ?", (deal_id,))
            state = await cursor.fetchone()

            if state:
                sheet_row = state["sheet_row"]
                current_sheet_row = await self.sheets.get_row(sheet_row)
                current_hash = _hash_row(current_sheet_row)

                if current_hash != state["hash_data"]:
                    sheet_modified = datetime.utcnow().isoformat()
                    pd_modified = deal.get("update_time", now)
                    if sheet_modified > pd_modified:
                        logger.info(f"Deal {deal_id}: sheet mas reciente, se omite escritura")
                        await self._log("pipedrive->sheet", deal_id, "skip_conflict", "ok")
                        return

                await self.sheets.update_row(sheet_row, row_values)
                new_hash = _hash_row(row_values)
                await db.execute(
                    """UPDATE sync_state SET last_modified_pipedrive = ?, hash_data = ? WHERE deal_id = ?""",
                    (now, new_hash, deal_id),
                )
            else:
                row_num = await self.sheets.append_row(row_values)
                new_hash = _hash_row(row_values)
                await db.execute(
                    """INSERT INTO sync_state (deal_id, sheet_row, last_modified_pipedrive, hash_data)
                       VALUES (?, ?, ?, ?)""",
                    (deal_id, row_num, now, new_hash),
                )

            await db.commit()
            await self._log("pipedrive->sheet", deal_id, "sync", "ok")
        except Exception as e:
            await self._log("pipedrive->sheet", deal_id, "sync", "error", str(e))
            logger.error(f"Error sincronizando deal {deal_id} a sheet: {e}")
            raise
        finally:
            await db.close()

    async def sync_sheet_to_pipedrive(self):
        """Detecta cambios en Google Sheets y los replica a Pipedrive."""
        mapping = load_field_mapping()
        mappings = mapping["mappings"]

        try:
            all_rows = await self.sheets.get_all_rows()
        except Exception as e:
            await self._log("sheet->pipedrive", None, "read_sheet", "error", str(e))
            return

        if len(all_rows) < 2:
            return

        data_rows = all_rows[1:]
        db = await get_db()
        try:
            for idx, row in enumerate(data_rows):
                sheet_row_num = idx + 2
                row_dict = _row_to_dict(row, mappings)
                deal_id_str = row_dict.get("id", "")
                current_hash = _hash_row(row)

                if not deal_id_str:
                    continue

                try:
                    deal_id = int(deal_id_str)
                except (ValueError, TypeError):
                    continue

                cursor = await db.execute("SELECT * FROM sync_state WHERE deal_id = ?", (deal_id,))
                state = await cursor.fetchone()

                if state and state["hash_data"] != current_hash:
                    now = datetime.utcnow().isoformat()
                    pd_modified = state["last_modified_pipedrive"] or ""

                    if now > pd_modified:
                        update_fields = {}
                        for m in mappings:
                            if not m.get("read_only", False) and m["pipedrive_field"] != "id":
                                val = row_dict.get(m["pipedrive_field"], "")
                                if m.get("type") in ("number", "integer"):
                                    try:
                                        val = float(val) if "." in str(val) else int(val)
                                    except (ValueError, TypeError):
                                        continue
                                update_fields[m["pipedrive_field"]] = val

                        if update_fields:
                            result = await self.pipedrive.update_deal(deal_id, update_fields)
                            if result:
                                await db.execute(
                                    """UPDATE sync_state
                                       SET last_modified_sheet = ?, hash_data = ?, sheet_row = ?
                                       WHERE deal_id = ?""",
                                    (now, current_hash, sheet_row_num, deal_id),
                                )
                                await db.commit()
                                await self._log("sheet->pipedrive", deal_id, "update", "ok")
                            else:
                                await self._log("sheet->pipedrive", deal_id, "update", "error", "Fallo API Pipedrive")
                elif not state:
                    await db.execute(
                        """INSERT INTO sync_state (deal_id, sheet_row, last_modified_sheet, hash_data)
                           VALUES (?, ?, ?, ?)""",
                        (deal_id, sheet_row_num, datetime.utcnow().isoformat(), current_hash),
                    )
                    await db.commit()
        finally:
            await db.close()

    async def full_sync(self):
        """Sincronizacion completa: Pipedrive -> Sheet, luego Sheet -> Pipedrive."""
        logger.info("Iniciando sincronizacion completa")
        try:
            deals = await self.pipedrive.get_all_deals()
            for deal in deals:
                await self.sync_deal_to_sheet(deal)
            await self.sync_sheet_to_pipedrive()
            await self._log("bidireccional", None, "full_sync", "ok")
            logger.info(f"Sincronizacion completa finalizada: {len(deals)} deals procesados")
        except Exception as e:
            await self._log("bidireccional", None, "full_sync", "error", str(e))
            logger.error(f"Error en sincronizacion completa: {e}")
            raise

    async def get_status(self) -> dict:
        db = await get_db()
        try:
            cursor = await db.execute("SELECT COUNT(*) as total FROM sync_state")
            row = await cursor.fetchone()
            total = row["total"] if row else 0

            cursor = await db.execute(
                "SELECT * FROM sync_log ORDER BY timestamp DESC LIMIT 1"
            )
            last_sync = await cursor.fetchone()

            cursor = await db.execute(
                "SELECT * FROM sync_log WHERE status = 'error' ORDER BY timestamp DESC LIMIT 10"
            )
            errors = await cursor.fetchall()

            google_ok = await self.sheets.is_authenticated()

            return {
                "google_conectado": google_ok,
                "ultima_sincronizacion": last_sync["timestamp"] if last_sync else None,
                "total_deals_sincronizados": total,
                "errores_recientes": [
                    {"deal_id": e["deal_id"], "error": e["error"], "timestamp": e["timestamp"]}
                    for e in errors
                ],
            }
        finally:
            await db.close()
