"""Servicio de integracion con Google Sheets API v4."""

import json
from datetime import datetime
from typing import Optional

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from config import GOOGLE_SPREADSHEET_ID, GOOGLE_SHEET_NAME
from database import get_db


class GoogleSheetsService:

    def __init__(self):
        self.spreadsheet_id = GOOGLE_SPREADSHEET_ID
        self.sheet_name = GOOGLE_SHEET_NAME
        self._service = None

    async def _load_credentials(self) -> Optional[Credentials]:
        """Carga credenciales OAuth2 desde SQLite y refresca si es necesario."""
        db = await get_db()
        try:
            row = await db.execute("SELECT * FROM google_tokens WHERE id = 1")
            token_row = await row.fetchone()
            if not token_row:
                return None

            creds = Credentials(
                token=token_row["access_token"],
                refresh_token=token_row["refresh_token"],
                token_uri=token_row["token_uri"],
                client_id=token_row["client_id"],
                client_secret=token_row["client_secret"],
            )

            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                await db.execute(
                    """UPDATE google_tokens SET access_token = ?, expiry = ? WHERE id = 1""",
                    (creds.token, creds.expiry.isoformat() if creds.expiry else None),
                )
                await db.commit()

            return creds
        finally:
            await db.close()

    async def _get_service(self):
        if self._service:
            return self._service
        creds = await self._load_credentials()
        if not creds:
            raise Exception("Google no autenticado. Inicia sesion en /auth/google")
        self._service = build("sheets", "v4", credentials=creds)
        return self._service

    def _invalidate(self):
        self._service = None

    async def is_authenticated(self) -> bool:
        try:
            creds = await self._load_credentials()
            return creds is not None and creds.valid
        except Exception:
            return False

    async def get_all_rows(self) -> list[list[str]]:
        """Retorna todas las filas de la hoja (incluye encabezado)."""
        service = await self._get_service()
        result = service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=f"{self.sheet_name}",
        ).execute()
        return result.get("values", [])

    async def get_headers(self) -> list[str]:
        service = await self._get_service()
        result = service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=f"{self.sheet_name}!1:1",
        ).execute()
        values = result.get("values", [[]])
        return values[0] if values else []

    async def ensure_headers(self, headers: list[str]):
        """Crea encabezados si la hoja esta vacia."""
        existing = await self.get_headers()
        if not existing:
            service = await self._get_service()
            service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=f"{self.sheet_name}!A1",
                valueInputOption="RAW",
                body={"values": [headers]},
            ).execute()

    async def append_row(self, values: list) -> int:
        """Agrega una fila y retorna el numero de fila."""
        service = await self._get_service()
        result = service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=f"{self.sheet_name}",
            valueInputOption="RAW",
            insertDataOption="INSERT_ROWS",
            body={"values": [values]},
        ).execute()
        updated_range = result.get("updates", {}).get("updatedRange", "")
        try:
            row_num = int(updated_range.split("!")[-1].split(":")[0].replace(self.sheet_name, "").lstrip("A"))
        except (ValueError, IndexError):
            rows = await self.get_all_rows()
            row_num = len(rows)
        return row_num

    async def update_row(self, row_number: int, values: list):
        """Actualiza una fila completa."""
        service = await self._get_service()
        end_col = chr(ord("A") + len(values) - 1)
        range_str = f"{self.sheet_name}!A{row_number}:{end_col}{row_number}"
        service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=range_str,
            valueInputOption="RAW",
            body={"values": [values]},
        ).execute()

    async def get_row(self, row_number: int) -> list[str]:
        service = await self._get_service()
        result = service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=f"{self.sheet_name}!{row_number}:{row_number}",
        ).execute()
        values = result.get("values", [[]])
        return values[0] if values else []

    async def save_tokens(self, credentials: Credentials):
        """Guarda tokens OAuth2 en SQLite."""
        db = await get_db()
        try:
            await db.execute("DELETE FROM google_tokens WHERE id = 1")
            await db.execute(
                """INSERT INTO google_tokens (id, access_token, refresh_token, token_uri, client_id, client_secret, expiry)
                   VALUES (1, ?, ?, ?, ?, ?, ?)""",
                (
                    credentials.token,
                    credentials.refresh_token,
                    credentials.token_uri,
                    credentials.client_id,
                    credentials.client_secret,
                    credentials.expiry.isoformat() if credentials.expiry else None,
                ),
            )
            await db.commit()
        finally:
            await db.close()
        self._invalidate()
