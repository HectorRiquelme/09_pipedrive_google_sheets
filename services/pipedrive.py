"""Servicio de integracion con Pipedrive API v1."""

import httpx
from typing import Optional
from config import PIPEDRIVE_API_TOKEN, PIPEDRIVE_BASE_URL


class PipedriveService:

    def __init__(self):
        self.base_url = PIPEDRIVE_BASE_URL
        self.api_token = PIPEDRIVE_API_TOKEN

    def _params(self, extra: Optional[dict] = None) -> dict:
        params = {"api_token": self.api_token}
        if extra:
            params.update(extra)
        return params

    async def get_all_deals(self, start: int = 0, limit: int = 100) -> list:
        """Obtiene todos los deals paginados."""
        all_deals = []
        async with httpx.AsyncClient(timeout=30) as client:
            while True:
                resp = await client.get(
                    f"{self.base_url}/deals",
                    params=self._params({"start": start, "limit": limit}),
                )
                data = resp.json()
                if not data.get("success") or not data.get("data"):
                    break
                all_deals.extend(data["data"])
                pagination = data.get("additional_data", {}).get("pagination", {})
                if not pagination.get("more_items_in_collection"):
                    break
                start = pagination.get("next_start", start + limit)
        return all_deals

    async def get_deal(self, deal_id: int) -> Optional[dict]:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                f"{self.base_url}/deals/{deal_id}",
                params=self._params(),
            )
            data = resp.json()
            if data.get("success"):
                return data["data"]
        return None

    async def update_deal(self, deal_id: int, fields: dict) -> Optional[dict]:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.put(
                f"{self.base_url}/deals/{deal_id}",
                params=self._params(),
                json=fields,
            )
            data = resp.json()
            if data.get("success"):
                return data["data"]
        return None

    async def create_deal(self, fields: dict) -> Optional[dict]:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self.base_url}/deals",
                params=self._params(),
                json=fields,
            )
            data = resp.json()
            if data.get("success"):
                return data["data"]
        return None

    def extract_deal_data(self, deal: dict, mappings: list) -> dict:
        """Extrae campos del deal segun el mapeo configurado."""
        result = {}
        for m in mappings:
            field = m["pipedrive_field"]
            if field == "owner_name":
                owner = deal.get("owner_id", {})
                result[field] = owner.get("name", "") if isinstance(owner, dict) else ""
            else:
                result[field] = deal.get(field, "")
        return result
