from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class StaffStatusUpdate(BaseModel):
    active: bool


class AdminHealthResponse(BaseModel):
    status: Literal["healthy", "unhealthy"]
    backend_operational: bool
    database_reachable: bool
    hostname: str
    server_ip: str
    timestamp: datetime


class ConnectionMonitorResponse(BaseModel):
    active_user_count: int
    total_websocket_connections: int
    connected_by_role: dict[str, int]
    timestamp: datetime


class AuditLogResponse(BaseModel):
    id: int
    actor_id: int | None
    actor_name: str | None = None
    action: str
    target_type: str
    target_id: int | None
    details: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
