"""
Client for talking to Layer 1 (the existing FastAPI backend that owns
assets, users, devices, resources, access decisions, audit logs, and
network relationships).

Layer 2 never re-implements identity/asset storage — it asks Layer 1.
If Layer 1 is unreachable or disabled (e.g. during local development of
Layer 2 in isolation), every method degrades gracefully and returns
conservative defaults so the rest of the engine keeps functioning.
"""
from __future__ import annotations

from typing import Any, Optional

import httpx

from intelligence.core.config import settings


class Layer1Client:
    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None):
        self.base_url = (base_url or settings.LAYER1_BASE_URL).rstrip("/")
        self.timeout = timeout or settings.LAYER1_TIMEOUT_SECONDS
        self.enabled = settings.LAYER1_ENABLED

    async def _get(self, path: str) -> Optional[Any]:
        if not self.enabled:
            return None
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.get(f"{self.base_url}{path}")
                resp.raise_for_status()
                return resp.json()
        except Exception:
            # Network partition / Layer 1 down / bad response — degrade gracefully.
            return None

    async def get_asset(self, asset_id: str) -> Optional[dict]:
        return await self._get(f"/api/assets/{asset_id}")

    async def get_user(self, user_id: str) -> Optional[dict]:
        return await self._get(f"/api/users/{user_id}")

    async def get_device(self, device_id: str) -> Optional[dict]:
        return await self._get(f"/api/devices/{device_id}")

    async def get_resource(self, resource_id: str) -> Optional[dict]:
        return await self._get(f"/api/resources/{resource_id}")

    async def get_network_relationships(self) -> Optional[list[dict]]:
        """Expected shape: list of {source, target, relationship_type} edges."""
        return await self._get("/api/network")

    async def get_access_decisions(self, user_id: str) -> Optional[list[dict]]:
        return await self._get(f"/api/access-decisions?user={user_id}")

    async def get_asset_criticality(self, asset_id: str) -> float:
        """Returns 0.0-1.0. Falls back to 0.5 (medium) if Layer 1 is unavailable."""
        asset = await self.get_asset(asset_id)
        if asset and "criticality" in asset:
            try:
                return float(asset["criticality"])
            except (TypeError, ValueError):
                pass
        return 0.5

    async def get_device_trust_hint(self, device_id: str) -> Optional[float]:
        device = await self.get_device(device_id)
        if device and "trust_score" in device:
            try:
                return float(device["trust_score"])
            except (TypeError, ValueError):
                pass
        return None


layer1_client = Layer1Client()
