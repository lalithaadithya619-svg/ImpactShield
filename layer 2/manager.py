"""
WebSocket broadcast manager for /ws/events.

Any module in the engine (detector, risk engine, incident manager,
simulator...) can call `ws_manager.broadcast(...)` to push a live update.
Connections are held in memory; this process is the single source of
truth for who's currently listening.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger("intelligence.websocket")


class ConnectionManager:
    def __init__(self) -> None:
        self._connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)
        logger.info("WebSocket connected; total=%d", len(self._connections))

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)
        logger.info("WebSocket disconnected; total=%d", len(self._connections))

    async def broadcast(self, event_type: str, payload: dict[str, Any]) -> None:
        """Send a JSON envelope {type, timestamp, payload} to every connection."""
        message = json.dumps(
            {
                "type": event_type,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "payload": payload,
            },
            default=str,
        )
        dead: list[WebSocket] = []
        async with self._lock:
            connections = list(self._connections)
        for ws in connections:
            try:
                await ws.send_text(message)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.discard(ws)

    @property
    def active_count(self) -> int:
        return len(self._connections)


ws_manager = ConnectionManager()


# Canonical broadcast event type names — used consistently across modules
class WSEventTypes:
    SECURITY_EVENT = "security_event"
    RISK_CHANGE = "risk_change"
    TRUST_CHANGE = "trust_change"
    INCIDENT_CREATED = "incident_created"
    INCIDENT_UPDATED = "incident_updated"
    BLAST_RADIUS_CALCULATED = "blast_radius_calculated"
    CONTAINMENT = "containment"
    RECOVERY = "recovery"
    ANOMALY_DETECTED = "anomaly_detected"
    SIMULATION_STATUS = "simulation_status"
