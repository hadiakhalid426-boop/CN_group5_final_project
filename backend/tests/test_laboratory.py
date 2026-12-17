import asyncio
import json
from http.cookies import SimpleCookie
from urllib.parse import urlsplit

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app import middleware as app_middleware
from app.models.user import User
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.lab_request import LabRequest
from app.security import encrypt_field, hash_password
from app.routers import notifications

class ASGIResponse:
    def __init__(self, status_code: int, headers: list[tuple[bytes, bytes]], body: bytes):
        self.status_code = status_code
        self.headers = headers
        self.body = body

    def json(self):
        return json.loads(self.body.decode("utf-8"))


class LocalASGITestClient:
    """Minimal dependency-free ASGI client with cookie jar."""

    def __init__(self, asgi_app):
        self.app = asgi_app
        self.cookies: dict[str, str] = {}

    def request(self, method: str, url: str, json_body=None) -> ASGIResponse:
        parsed = urlsplit(url)
        body_bytes = (
            json.dumps(json_body).encode("utf-8") if json_body is not None else b""
        )
        headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
        if json_body is not None:
            headers.append((b"content-type", b"application/json"))
            headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))
        if self.cookies:
            cookie_header = "; ".join(f"{k}={v}" for k, v in self.cookies.items())
            headers.append((b"cookie", cookie_header.encode("ascii")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": parsed.path,
            "raw_path": parsed.path.encode("ascii"),
            "query_string": parsed.query.encode("ascii"),
            "headers": headers,
            "client": ("127.0.0.1", 50000),
            "server": ("testserver", 80),
        }

        async def _call():
            sent_body = False
            status_code = 500
            resp_headers: list[tuple[bytes, bytes]] = []
            chunks: list[bytes] = []

            async def receive():
                nonlocal sent_body
                if not sent_body:
                    sent_body = True
                    return {"type": "http.request", "body": body_bytes, "more_body": False}
                return {"type": "http.disconnect"}

            async def send(message):
                nonlocal status_code, resp_headers
                if message["type"] == "http.response.start":
                    status_code = message["status"]
                    resp_headers = message.get("headers", [])
                elif message["type"] == "http.response.body":
                    chunks.append(message.get("body", b""))

            await self.app(scope, receive, send)
            return ASGIResponse(status_code, resp_headers, b"".join(chunks))

        response = asyncio.run(_call())
        for name, value in response.headers:
            if name.lower() == b"set-cookie":
                cookie = SimpleCookie()
                cookie.load(value.decode("latin-1"))
                for key, morsel in cookie.items():
                    self.cookies[key] = morsel.value
        return response

    def get(self, url: str) -> ASGIResponse:
        return self.request("GET", url)

    def post(self, url: str, json=None) -> ASGIResponse:
        return self.request("POST", url, json_body=json)

    def patch(self, url: str, json=None) -> ASGIResponse:
        return self.request("PATCH", url, json_body=json)


@pytest.fixture()
def test_client(monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr(app_middleware, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(
        notifications,
        "SessionLocal",
        TestingSessionLocal,
    )

    # Seed isolated test users, patients, visits, and a lab request
    db = TestingSessionLocal()
    try:
        admin = User(
            name="Admin User",
            email="admin@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="admin",
            department_role=None,
            active=True,
        )
        doctor1 = User(
            name="Dr. Hadia",
            email="doctor1@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="user",
            department_role="doctor",
            active=True,
        )
        doctor2 = User(
            name="Dr. Other",
            email="doctor2@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="user",
            department_role="doctor",
            active=True,
        )
        lab_tech = User(
            name="Hassaan Lab",
            email="lab@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="user",
            department_role="lab",
            active=True,
        )
        receptionist = User(
            name="Mehwish Reception",
            email="reception@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="user",
            department_role="receptionist",
            active=True,
        )
        pharmacist = User(
            name="Pharmacy Staff",
            email="pharmacy@example.com",
            password_hash=hash_password("TestPass123!"),
            account_role="user",
            department_role="pharmacy",
            active=True,
        )
        db.add_all([admin, doctor1, doctor2, lab_tech, receptionist, pharmacist])
        db.commit()
        for u in (admin, doctor1, doctor2, lab_tech, receptionist, pharmacist):
            db.refresh(u)

        patient1 = Patient(
            full_name="Integration Test Patient",
            age=32,
            gender="female",
            phone=encrypt_field("03001234567"),
            address="Lahore",
        )
        patient2 = Patient(
            full_name="Ali Raza",
            age=45,
            gender="male",
            phone=encrypt_field("03007654321"),
            address="Lahore",
        )
        db.add_all([patient1, patient2])
        db.commit()
        db.refresh(patient1)
        db.refresh(patient2)

        visit1 = Visit(
            patient_id=patient1.id,
            doctor_id=doctor1.id,
            reason="Routine checkup and fever",
            status="in_progress",
        )
        visit2 = Visit(
            patient_id=patient2.id,
            doctor_id=doctor2.id,
            reason="Chest pain evaluation",
            status="scheduled",
        )
        db.add_all([visit1, visit2])
        db.commit()
        db.refresh(visit1)
        db.refresh(visit2)

        lab_req1 = LabRequest(
            visit_id=visit1.id,
            requested_by=doctor1.id,
            test_name="Blood Test",
            instructions="Fasting CBC and ESR",
            status="pending",
        )
        lab_req2 = LabRequest(
            visit_id=visit2.id,
            requested_by=doctor2.id,
            test_name="Lipid Profile",
            instructions="Check cholesterol levels",
            status="pending",
        )
        db.add_all([lab_req1, lab_req2])
        db.commit()
    finally:
        db.close()

    yield LocalASGITestClient(app)

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def login_as(client: LocalASGITestClient, email: str):
    res = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "TestPass123!"},
    )
    assert res.status_code == 200
    return res.json()["data"]


def test_lab_login_and_dashboard_summary(test_client: LocalASGITestClient):
    user = login_as(test_client, "lab@example.com")
    assert user["department_role"] == "lab"

    summary_res = test_client.get("/api/v1/lab-requests/summary")
    assert summary_res.status_code == 200
    body = summary_res.json()
    assert body["success"] is True
    data = body["data"]
    assert data["total_requests"] == 2
    assert data["pending_requests"] == 2
    assert data["completed_requests"] == 0
    assert len(data["recent_requests"]) == 2
    assert data["recent_requests"][0]["patient_name"] is not None


def test_lab_list_search_filter_and_details(test_client: LocalASGITestClient):
    login_as(test_client, "lab@example.com")

    # Search by patient name
    res = test_client.get("/api/v1/lab-requests/?search=Integration")
    assert res.status_code == 200
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["patient_name"] == "Integration Test Patient"
    assert items[0]["test_name"] == "Blood Test"
    assert items[0]["requested_by_name"] == "Dr. Hadia"
    assert items[0]["visit_reason"] == "Routine checkup and fever"

    # Search by test name
    res = test_client.get("/api/v1/lab-requests/?search=lipid")
    assert res.status_code == 200
    items = res.json()["data"]
    assert len(items) == 1
    assert items[0]["patient_name"] == "Ali Raza"

    # Invalid status filter
    bad_status = test_client.get("/api/v1/lab-requests/?status=invalid")
    assert bad_status.status_code == 400

    # Individual request details
    detail = test_client.get("/api/v1/lab-requests/1")
    assert detail.status_code == 200
    req_data = detail.json()["data"]
    assert req_data["instructions"] == "Fasting CBC and ESR"
    assert req_data["status"] == "pending"


def test_lab_submit_result_validation_and_completion(test_client: LocalASGITestClient):
    login_as(test_client, "lab@example.com")

    # Whitespace-only result must be rejected
    empty_res = test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "   "},
    )
    assert empty_res.status_code == 400

    # Submit valid result
    submit_res = test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "WBC 6.5 x10^9/L, Hemoglobin 13.8 g/dL - Normal"},
    )
    assert submit_res.status_code == 200
    updated = submit_res.json()["data"]
    assert updated["status"] == "completed"
    assert updated["result"] == "WBC 6.5 x10^9/L, Hemoglobin 13.8 g/dL - Normal"
    assert updated["completed_by_name"] == "Hassaan Lab"
    assert updated["completed_at"] is not None

    # Completed request cannot be submitted again
    resubmit = test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "Modified result"},
    )
    assert resubmit.status_code == 400

    # Filter completed & pending
    completed_list = test_client.get("/api/v1/lab-requests/?status=completed").json()["data"]
    pending_list = test_client.get("/api/v1/lab-requests/?status=pending").json()["data"]
    assert len(completed_list) == 1
    assert completed_list[0]["id"] == 1
    assert len(pending_list) == 1
    assert pending_list[0]["id"] == 2

    # Summary reflects updated counts
    summary = test_client.get("/api/v1/lab-requests/summary").json()["data"]
    assert summary["total_requests"] == 2
    assert summary["pending_requests"] == 1
    assert summary["completed_requests"] == 1


def test_lab_authorization_rules(test_client: LocalASGITestClient):
    # Unauthenticated blocked
    assert test_client.get("/api/v1/lab-requests/").status_code == 401
    assert test_client.get("/api/v1/lab-requests/summary").status_code == 401

    # Non-lab/non-doctor departments blocked
    for email in ("admin@example.com", "reception@example.com", "pharmacy@example.com"):
        login_as(test_client, email)
        assert test_client.get("/api/v1/lab-requests/").status_code == 403
        assert test_client.get("/api/v1/lab-requests/summary").status_code == 403
        assert test_client.patch(
            "/api/v1/lab-requests/1/result",
            json={"result": "Unauthorized"},
        ).status_code == 403

    # Doctor cannot submit lab results and only sees own visits
    login_as(test_client, "doctor1@example.com")
    assert test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "Doctor cannot submit"},
    ).status_code == 403
    doc_list = test_client.get("/api/v1/lab-requests/").json()["data"]
    assert len(doc_list) == 1
    assert doc_list[0]["id"] == 1
    assert test_client.get("/api/v1/lab-requests/2").status_code == 403
def test_lab_completion_creates_doctor_notification(
    test_client: LocalASGITestClient
):
    # Lab technician completes the request
    login_as(test_client, "lab@example.com")

    response = test_client.patch(
        "/api/v1/lab-requests/1/result",
        json={"result": "Normal"}
    )

    assert response.status_code == 200

    # Only the requesting doctor should receive the notification
    login_as(test_client, "doctor1@example.com")

    notifications_response = test_client.get(
        "/api/v1/notifications"
    )

    assert notifications_response.status_code == 200

    data = notifications_response.json()["data"]

    assert len(data) == 1
    assert data[0]["event_type"] == "lab_result_completed"
    assert data[0]["record_id"] == 1

    # Another doctor must not receive it
    login_as(test_client, "doctor2@example.com")

    other_response = test_client.get("/api/v1/notifications")

    assert other_response.status_code == 200
    assert other_response.json()["data"] == []
