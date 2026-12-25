
import asyncio
import json
import logging
from datetime import datetime, timezone
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from jwt import PyJWTError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import JWT_EXPIRY_MINUTES
from app.database import SessionLocal, get_db
from app.dependencies import get_current_user
from app.models.notification import Notification
from app.models.user import User
from app.security import decode_access_token


router = APIRouter(tags=["Notifications"])
logger = logging.getLogger(__name__)
WS_RECEIVE_TIMEOUT_SECONDS = 60


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[int, set[WebSocket]] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.setdefault(user_id, set()).add(websocket)
        logger.info("WebSocket connected for user %s", user_id)

    def disconnect(self, user_id: int, websocket: WebSocket):
        connections = self.active_connections.get(user_id)

        if connections:
            connections.discard(websocket)

            if not connections:
                self.active_connections.pop(user_id, None)

        logger.info("WebSocket disconnected for user %s", user_id)

    async def send_to_user(self, user_id: int, event: dict):
        connections = self.active_connections.get(user_id, set())

        for connection in list(connections):
            try:
                await connection.send_json(event)
            except Exception:
                self.disconnect(user_id, connection)

    def is_connected(self, user_id: int) -> bool:
        return bool(self.active_connections.get(user_id))


manager = ConnectionManager()


def get_authenticated_user(token: str):
    try:
        payload = decode_access_token(token)
        user_id = int(payload["sub"])

        db = SessionLocal()
        try:
            user = db.get(User, user_id)

            if user is None or not user.active:
                return None

            return user.id
        finally:
            db.close()

    except (PyJWTError, ValueError, TypeError, KeyError):
        return None


@router.websocket("/ws")
async def websocket_notifications(websocket: WebSocket):
    origin = websocket.headers.get("origin")
    host = websocket.headers.get("host")

    if origin and host:
        origin_host = urlparse(origin).netloc

        if origin_host.lower() != host.lower():
            await websocket.close(code=1008)
            return

    token = websocket.cookies.get("token")

    if not token:
        await websocket.close(code=1008)
        return

    user_id = get_authenticated_user(token)

    if user_id is None:
        await websocket.close(code=1008)
        return

    await manager.connect(user_id, websocket)

    try:
        while True:
            try:
                message = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=WS_RECEIVE_TIMEOUT_SECONDS,
                )
            except asyncio.TimeoutError:
                if get_authenticated_user(token) is None:
                    await websocket.close(code=1008)
                    break
                try:
                    await websocket.send_json({
                        "type": "ping",
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    })
                except Exception:
                    break
                continue

            if get_authenticated_user(token) is None:
                await websocket.close(code=1008)
                break

            try:
                data = json.loads(message)
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON message"
                })
                continue

            if data.get("type") == "ping":
                await websocket.send_json({
                    "type": "pong",
                    "timestamp": datetime.now(timezone.utc).isoformat()
                })

    except WebSocketDisconnect:
        pass

    finally:
        manager.disconnect(user_id, websocket)


@router.get("/api/v1/notifications")
def get_notifications(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notifications = db.scalars(
        select(Notification)
        .where(Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .limit(limit)
    ).all()

    return {
        "success": True,
        "message": "Notifications retrieved successfully",
        "data": [
            {
                "id": item.id,
                "event_type": item.event_type,
                "record_id": item.record_id,
                "created_at": item.created_at,
                "read_at": item.read_at
            }
            for item in notifications
        ]
    }


@router.patch("/api/v1/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notification = db.get(Notification, notification_id)

    # Do not reveal whether another user's notification exists.
    if notification is None or notification.recipient_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Notification not found"
        )

    if notification.read_at is None:
        notification.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(notification)

    return {
        "success": True,
        "message": "Notification marked as read",
        "data": {
            "id": notification.id,
            "read_at": notification.read_at
        }
    }


async def create_and_send_notification(
    recipient_id: int,
    event_type: str,
    record_id: int | None = None
):
    """Save a notification first, then send it if the user is connected."""

    db = SessionLocal()

    try:
        notification = Notification(
            recipient_id=recipient_id,
            event_type=event_type,
            record_id=record_id
        )

        db.add(notification)
        db.commit()
        db.refresh(notification)

        event = {
            "type": "notification",
            "id": notification.id,
            "event_type": notification.event_type,
            "record_id": notification.record_id,
            "created_at": notification.created_at.isoformat()
        }

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()

    await manager.send_to_user(recipient_id, event)
