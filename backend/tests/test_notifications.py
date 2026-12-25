import asyncio
import json

from app.main import app
from app.routers import notifications
from app.routers.notifications import create_and_send_notification, manager
from tests.test_laboratory import (
    LocalASGITestClient,
    login_as,
    test_client,  # noqa: F401
)


class ASGIWebSocketSession:
    """In-process ASGI WebSocket client for testing /ws without external packages."""

    def __init__(self, asgi_app, token: str | None = None, origin: str | None = None):
        self.app = asgi_app
        self.in_queue: asyncio.Queue = asyncio.Queue()
        self.out_queue: asyncio.Queue = asyncio.Queue()
        self.task: asyncio.Task | None = None

        headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
        if token is not None:
            headers.append((b"cookie", f"token={token}".encode("ascii")))
        if origin is not None:
            headers.append((b"origin", origin.encode("ascii")))

        self.scope = {
            "type": "websocket",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "scheme": "ws",
            "path": "/ws",
            "raw_path": b"/ws",
            "query_string": b"",
            "headers": headers,
            "client": ("127.0.0.1", 50001),
            "server": ("testserver", 80),
        }

    async def start(self) -> dict:
        async def receive():
            return await self.in_queue.get()

        async def send(message):
            await self.out_queue.put(message)

        await self.in_queue.put({"type": "websocket.connect"})
        self.task = asyncio.create_task(self.app(self.scope, receive, send))
        return await asyncio.wait_for(self.out_queue.get(), timeout=2.0)

    async def send_json(self, payload: dict):
        await self.in_queue.put(
            {"type": "websocket.receive", "text": json.dumps(payload)}
        )

    async def send_text(self, text: str):
        await self.in_queue.put({"type": "websocket.receive", "text": text})

    async def receive_json(self, timeout: float = 2.0) -> dict:
        msg = await asyncio.wait_for(self.out_queue.get(), timeout=timeout)
        assert msg["type"] == "websocket.send", f"Unexpected ASGI message: {msg}"
        return json.loads(msg["text"])

    async def close(self):
        await self.in_queue.put({"type": "websocket.disconnect", "code": 1000})
        if self.task is not None:
            await asyncio.wait_for(self.task, timeout=2.0)


def test_websocket_rejects_unauthenticated_and_invalid_connections(
    test_client: LocalASGITestClient,
):
    login_as(test_client, "doctor1@example.com")
    token = test_client.cookies["token"]

    async def _run():
        # No token cookie
        ws_no_auth = ASGIWebSocketSession(app, token=None)
        first_msg = await ws_no_auth.start()
        assert first_msg["type"] == "websocket.close"
        assert first_msg["code"] == 1008
        await ws_no_auth.task

        # Invalid token
        ws_bad_token = ASGIWebSocketSession(app, token="invalid.jwt.token")
        first_msg = await ws_bad_token.start()
        assert first_msg["type"] == "websocket.close"
        assert first_msg["code"] == 1008
        await ws_bad_token.task

        # Cross-origin rejected
        ws_bad_origin = ASGIWebSocketSession(
            app, token=token, origin="https://evil.example.com"
        )
        first_msg = await ws_bad_origin.start()
        assert first_msg["type"] == "websocket.close"
        assert first_msg["code"] == 1008
        await ws_bad_origin.task

    asyncio.run(_run())


def test_websocket_rejects_inactive_user(test_client: LocalASGITestClient):
    # Doctor logs in while active to obtain token
    doc = login_as(test_client, "doctor1@example.com")
    doc_token = test_client.cookies["token"]

    # Admin deactivates doctor1
    login_as(test_client, "admin@example.com")
    res = test_client.patch(
        f"/api/v1/admin/users/{doc['id']}/status",
        json={"active": False},
    )
    assert res.status_code == 200

    async def _run():
        ws = ASGIWebSocketSession(app, token=doc_token)
        first_msg = await ws.start()
        assert first_msg["type"] == "websocket.close"
        assert first_msg["code"] == 1008
        await ws.task

    asyncio.run(_run())


def test_websocket_auth_heartbeat_multiple_connections_and_cleanup(
    test_client: LocalASGITestClient, monkeypatch
):
    monkeypatch.setattr(notifications, "WS_RECEIVE_TIMEOUT_SECONDS", 0.05)

    doc1 = login_as(test_client, "doctor1@example.com")
    doc1_token = test_client.cookies["token"]

    async def _run():
        ws1 = ASGIWebSocketSession(app, token=doc1_token)
        ws2 = ASGIWebSocketSession(app, token=doc1_token)

        assert (await ws1.start())["type"] == "websocket.accept"
        assert (await ws2.start())["type"] == "websocket.accept"
        assert manager.is_connected(doc1["id"]) is True
        assert len(manager.active_connections[doc1["id"]]) == 2

        # Client-initiated ping -> pong
        await ws1.send_json({"type": "ping"})
        pong = await ws1.receive_json()
        assert pong["type"] == "pong"
        assert "timestamp" in pong

        # Invalid JSON -> error message
        await ws1.send_text("not-json")
        err = await ws1.receive_json()
        assert err["type"] == "error"

        # Server-side timeout heartbeat -> ping
        server_ping = await ws2.receive_json(timeout=1.0)
        assert server_ping["type"] == "ping"

        # Broadcast notification reaches both connections for doctor1
        await create_and_send_notification(doc1["id"], "test_event", 99)
        msg1 = await ws1.receive_json()
        msg2 = await ws2.receive_json()
        # Drain any pending server ping if timeout fired concurrently
        if msg1["type"] == "ping":
            msg1 = await ws1.receive_json()
        if msg2["type"] == "ping":
            msg2 = await ws2.receive_json()
        assert msg1["type"] == "notification"
        assert msg1["event_type"] == "test_event"
        assert msg1["record_id"] == 99
        assert msg2["event_type"] == "test_event"

        # Disconnect first socket -> user still connected via second
        await ws1.close()
        assert manager.is_connected(doc1["id"]) is True
        assert len(manager.active_connections[doc1["id"]]) == 1

        # Disconnect second socket -> user fully cleaned up
        await ws2.close()
        assert manager.is_connected(doc1["id"]) is False

    asyncio.run(_run())


def test_websocket_user_isolation_and_live_lab_pharmacy_delivery(
    test_client: LocalASGITestClient,
):
    doc1 = login_as(test_client, "doctor1@example.com")
    doc1_token = test_client.cookies["token"]

    doc2 = login_as(test_client, "doctor2@example.com")
    doc2_token = test_client.cookies["token"]

    async def _run():
        ws_doc1 = ASGIWebSocketSession(app, token=doc1_token)
        ws_doc2 = ASGIWebSocketSession(app, token=doc2_token)
        assert (await ws_doc1.start())["type"] == "websocket.accept"
        assert (await ws_doc2.start())["type"] == "websocket.accept"

        # Lab completes request 1 (requested by doctor1)
        await create_and_send_notification(doc1["id"], "lab_result_completed", 1)
        notif = await ws_doc1.receive_json()
        assert notif["event_type"] == "lab_result_completed"
        assert notif["record_id"] == 1

        # doctor2 must NOT receive doctor1's notification
        assert ws_doc2.out_queue.empty()

        # Pharmacy dispenses prescription (prescribed by doctor1)
        await create_and_send_notification(doc1["id"], "prescription_dispensed", 10)
        rx_notif = await ws_doc1.receive_json()
        assert rx_notif["event_type"] == "prescription_dispensed"
        assert rx_notif["record_id"] == 10
        assert ws_doc2.out_queue.empty()

        await ws_doc1.close()
        await ws_doc2.close()

    asyncio.run(_run())


def test_offline_notification_persistence_and_read_authorization(
    test_client: LocalASGITestClient,
):
    # Unauthenticated API requests must return 401
    assert test_client.get("/api/v1/notifications").status_code == 401
    assert test_client.patch("/api/v1/notifications/1/read").status_code == 401

    # Lab submits result while doctor1 is offline
    login_as(test_client, "lab@example.com")
    res = test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "Hemoglobin 14.2 g/dL"},
    )
    assert res.status_code == 200

    # doctor1 retrieves persisted offline notification
    login_as(test_client, "doctor1@example.com")
    list_res = test_client.get("/api/v1/notifications")
    assert list_res.status_code == 200
    items = list_res.json()["data"]
    assert len(items) == 1
    notif_id = items[0]["id"]
    assert items[0]["read_at"] is None

    # doctor2 cannot mark doctor1's notification as read
    login_as(test_client, "doctor2@example.com")
    forbidden_read = test_client.patch(f"/api/v1/notifications/{notif_id}/read")
    assert forbidden_read.status_code == 404

    # doctor1 marks their own notification as read
    login_as(test_client, "doctor1@example.com")
    read_res = test_client.patch(f"/api/v1/notifications/{notif_id}/read")
    assert read_res.status_code == 200
    assert read_res.json()["data"]["read_at"] is not None

    # Persisted as read on subsequent fetch
    refetched = test_client.get("/api/v1/notifications").json()["data"]
    assert refetched[0]["read_at"] is not None
