import socket
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import SERVER_IP
from app.database import get_db
from app.dependencies import require_admin
from app.models.audit_log import AuditLog
from app.models.user import User
from app.routers.notifications import manager
from app.schemas.admin import (
    AdminHealthResponse,
    AuditLogResponse,
    ConnectionMonitorResponse,
    StaffStatusUpdate,
)
from app.schemas.auth import UserResponse


router = APIRouter(
    prefix="/api/v1/admin",
    tags=["Administration"]
)

VALID_ROLE_FILTERS = {"admin", "receptionist", "doctor", "lab", "pharmacy"}


def record_audit_event(
    db: Session,
    actor_id: int | None,
    action: str,
    target_type: str,
    target_id: int | None = None,
    details: str | None = None,
) -> AuditLog:
    """Queue an audit log entry in the current database transaction."""
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
    )
    db.add(entry)
    return entry


@router.get("/users")
def list_users(
    role: str | None = None,
    active: bool | None = None,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = select(User)

    if role is not None:
        normalized_role = role.strip().lower()
        if normalized_role not in VALID_ROLE_FILTERS:
            raise HTTPException(
                status_code=400,
                detail="Invalid role filter",
            )
        if normalized_role == "admin":
            query = query.where(User.account_role == "admin")
        else:
            query = query.where(User.department_role == normalized_role)

    if active is not None:
        query = query.where(User.active.is_(active))

    users = db.scalars(query.order_by(User.id)).all()

    return {
        "success": True,
        "message": "Staff accounts retrieved successfully",
        "data": [
            UserResponse.model_validate(user)
            for user in users
        ],
    }


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    data: StaffStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    if user_id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="Cannot change your own account status",
        )

    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            status_code=404,
            detail="Staff account not found",
        )

    user.active = data.active
    record_audit_event(
        db,
        actor_id=admin.id,
        action="staff_status_updated",
        target_type="user",
        target_id=user.id,
        details=f"active={data.active}",
    )
    db.commit()
    db.refresh(user)

    return {
        "success": True,
        "message": "Staff account status updated successfully",
        "data": UserResponse.model_validate(user),
    }


@router.get("/health")
def admin_health(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    database_reachable = False

    try:
        db.execute(text("SELECT 1"))
        database_reachable = True
    except SQLAlchemyError:
        database_reachable = False

    health_data = AdminHealthResponse(
        status="healthy" if database_reachable else "unhealthy",
        backend_operational=True,
        database_reachable=database_reachable,
        hostname=socket.gethostname(),
        server_ip=SERVER_IP,
        timestamp=datetime.now(timezone.utc),
    )

    return {
        "success": True,
        "message": "Admin system health retrieved successfully",
        "data": health_data,
    }


@router.get("/connections")
def admin_connections(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    connected_user_ids = list(manager.active_connections.keys())
    total_connections = sum(
        len(conns) for conns in manager.active_connections.values()
    )

    connected_by_role: dict[str, int] = {}
    if connected_user_ids:
        users = db.scalars(
            select(User).where(User.id.in_(connected_user_ids))
        ).all()
        for user in users:
            role_label = (
                "admin"
                if user.account_role == "admin"
                else (user.department_role or "user")
            )
            connected_by_role[role_label] = (
                connected_by_role.get(role_label, 0) + 1
            )

    monitor_data = ConnectionMonitorResponse(
        active_user_count=len(connected_user_ids),
        total_websocket_connections=total_connections,
        connected_by_role=connected_by_role,
        timestamp=datetime.now(timezone.utc),
    )

    return {
        "success": True,
        "message": "Active connection summary retrieved successfully",
        "data": monitor_data,
    }


@router.get("/audit-logs")
def list_audit_logs(
    action: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    query = select(AuditLog)

    if action is not None and action.strip():
        query = query.where(AuditLog.action == action.strip())

    logs = db.scalars(
        query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit)
    ).all()

    actor_ids = {log.actor_id for log in logs if log.actor_id is not None}
    actor_names: dict[int, str] = {}
    if actor_ids:
        actors = db.scalars(select(User).where(User.id.in_(actor_ids))).all()
        actor_names = {actor.id: actor.name for actor in actors}

    results = []
    for entry in logs:
        payload = AuditLogResponse.model_validate(entry).model_dump()
        payload["actor_name"] = (
            actor_names.get(entry.actor_id) if entry.actor_id is not None else None
        )
        results.append(AuditLogResponse.model_validate(payload))

    return {
        "success": True,
        "message": "Audit logs retrieved successfully",
        "data": results,
    }
