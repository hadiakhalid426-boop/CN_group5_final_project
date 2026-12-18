from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.main import app
from app.routers.notifications import manager
from tests.test_laboratory import (
    LocalASGITestClient,
    login_as,
    test_client,  # noqa: F401
)


def test_admin_staff_listing_and_filters(test_client: LocalASGITestClient):
    login_as(test_client, "admin@example.com")

    all_res = test_client.get("/api/v1/admin/users")
    assert all_res.status_code == 200
    users = all_res.json()["data"]
    assert len(users) == 6
    for user in users:
        assert "password_hash" not in user
        assert "password" not in user
        assert {"id", "name", "email", "account_role", "department_role", "active"} <= set(
            user.keys()
        )

    lab_res = test_client.get("/api/v1/admin/users?role=lab")
    assert lab_res.status_code == 200
    lab_users = lab_res.json()["data"]
    assert len(lab_users) == 1
    assert lab_users[0]["department_role"] == "lab"

    admin_res = test_client.get("/api/v1/admin/users?role=admin")
    assert admin_res.status_code == 200
    admin_users = admin_res.json()["data"]
    assert len(admin_users) == 1
    assert admin_users[0]["account_role"] == "admin"

    active_res = test_client.get("/api/v1/admin/users?active=true")
    assert active_res.status_code == 200
    assert len(active_res.json()["data"]) == 6

    inactive_res = test_client.get("/api/v1/admin/users?active=false")
    assert inactive_res.status_code == 200
    assert inactive_res.json()["data"] == []

    bad_role = test_client.get("/api/v1/admin/users?role=invalid_role")
    assert bad_role.status_code == 400


def test_admin_system_health_and_db_error(test_client: LocalASGITestClient):
    login_as(test_client, "admin@example.com")

    healthy_res = test_client.get("/api/v1/admin/health")
    assert healthy_res.status_code == 200
    data = healthy_res.json()["data"]
    assert data["status"] == "healthy"
    assert data["backend_operational"] is True
    assert data["database_reachable"] is True
    assert "hostname" in data
    assert "server_ip" in data
    assert "DATABASE_URL" not in str(data)

    # Simulate database failure on health check query
    original_override = app.dependency_overrides[get_db]

    class FailingSession:
        def __init__(self, real_db):
            self._real_db = real_db

        def execute(self, *args, **kwargs):
            raise SQLAlchemyError("Simulated connection error")

        def get(self, *args, **kwargs):
            return self._real_db.get(*args, **kwargs)

    def failing_get_db():
        real_gen = original_override()
        real_db = next(real_gen)
        try:
            yield FailingSession(real_db)
        finally:
            try:
                next(real_gen)
            except StopIteration:
                pass

    app.dependency_overrides[get_db] = failing_get_db
    try:
        unhealthy_res = test_client.get("/api/v1/admin/health")
        assert unhealthy_res.status_code == 200
        unhealthy_data = unhealthy_res.json()["data"]
        assert unhealthy_data["status"] == "unhealthy"
        assert unhealthy_data["backend_operational"] is True
        assert unhealthy_data["database_reachable"] is False
    finally:
        app.dependency_overrides[get_db] = original_override


def test_admin_connection_monitoring(test_client: LocalASGITestClient):
    login_as(test_client, "admin@example.com")

    empty_res = test_client.get("/api/v1/admin/connections")
    assert empty_res.status_code == 200
    empty_data = empty_res.json()["data"]
    assert empty_data["active_user_count"] == 0
    assert empty_data["total_websocket_connections"] == 0
    assert empty_data["connected_by_role"] == {}

    # Simulate active WebSocket connections for lab user (id=4) and doctor1 (id=2)
    dummy_ws_1 = object()
    dummy_ws_2 = object()
    dummy_ws_3 = object()
    manager.active_connections[4] = {dummy_ws_1, dummy_ws_2}
    manager.active_connections[2] = {dummy_ws_3}
    try:
        active_res = test_client.get("/api/v1/admin/connections")
        assert active_res.status_code == 200
        active_data = active_res.json()["data"]
        assert active_data["active_user_count"] == 2
        assert active_data["total_websocket_connections"] == 3
        assert active_data["connected_by_role"] == {"lab": 1, "doctor": 1}
        assert "email" not in str(active_data)
    finally:
        manager.active_connections.pop(4, None)
        manager.active_connections.pop(2, None)


def test_admin_audit_logs_and_staff_status(test_client: LocalASGITestClient):
    admin_user = login_as(test_client, "admin@example.com")

    # No invented historical audit logs
    initial_logs = test_client.get("/api/v1/admin/audit-logs")
    assert initial_logs.status_code == 200
    assert initial_logs.json()["data"] == []

    # Admin cannot deactivate themselves
    self_res = test_client.patch(
        f"/api/v1/admin/users/{admin_user['id']}/status",
        json={"active": False},
    )
    assert self_res.status_code == 400

    # Admin registers a new staff user -> audited
    reg_res = test_client.post(
        "/api/v1/auth/register",
        json={
            "name": "New Lab Tech",
            "email": "newlab@example.com",
            "password": "Password123!",
            "account_role": "user",
            "department_role": "lab",
        },
    )
    assert reg_res.status_code == 201
    new_user_id = reg_res.json()["data"]["id"]

    # Admin deactivates the new user -> audited
    status_res = test_client.patch(
        f"/api/v1/admin/users/{new_user_id}/status",
        json={"active": False},
    )
    assert status_res.status_code == 200
    assert status_res.json()["data"]["active"] is False

    # Filter inactive users confirms update
    inactive = test_client.get("/api/v1/admin/users?active=false").json()["data"]
    assert len(inactive) == 1
    assert inactive[0]["id"] == new_user_id

    # Audit logs contain both events
    logs_res = test_client.get("/api/v1/admin/audit-logs")
    assert logs_res.status_code == 200
    logs = logs_res.json()["data"]
    assert len(logs) == 2
    actions = {log["action"] for log in logs}
    assert actions == {"staff_registered", "staff_status_updated"}
    assert all(log["actor_name"] == "Admin User" for log in logs)

    filtered_logs = test_client.get(
        "/api/v1/admin/audit-logs?action=staff_registered"
    ).json()["data"]
    assert len(filtered_logs) == 1
    assert filtered_logs[0]["target_id"] == new_user_id


def test_admin_endpoints_require_admin_role(test_client: LocalASGITestClient):
    endpoints = [
        ("GET", "/api/v1/admin/users"),
        ("PATCH", "/api/v1/admin/users/2/status"),
        ("GET", "/api/v1/admin/health"),
        ("GET", "/api/v1/admin/connections"),
        ("GET", "/api/v1/admin/audit-logs"),
    ]

    # Unauthenticated blocked with 401
    for method, url in endpoints:
        res = test_client.request(
            method,
            url,
            json_body={"active": False} if method == "PATCH" else None,
        )
        assert res.status_code == 401

    # Non-admin roles blocked with 403
    for email in (
        "doctor1@example.com",
        "lab@example.com",
        "reception@example.com",
        "pharmacy@example.com",
    ):
        login_as(test_client, email)
        for method, url in endpoints:
            res = test_client.request(
                method,
                url,
                json_body={"active": False} if method == "PATCH" else None,
            )
            assert res.status_code == 403
