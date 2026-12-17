
from tests.test_laboratory import (
    test_client,
    login_as,
    LocalASGITestClient,
)


def add_medicine(client: LocalASGITestClient, name="paracetamol", stock=10):
    return client.post(
        "/api/v1/medicines",
        json={
            "name": name,
            "stock_quantity": stock,
        },
    )


def create_prescription(
    client: LocalASGITestClient,
    medicine_id: int,
    visit_id=1,
    quantity=3,
):
    return client.post(
        "/api/v1/prescriptions",
        json={
            "visit_id": visit_id,
            "medicine_id": medicine_id,
            "dosage": "500mg twice daily",
            "instructions": "After meals",
            "quantity": quantity,
        },
    )


def test_pharmacy_inventory_and_stock_update(
    test_client: LocalASGITestClient,
):
    # Only pharmacy staff can add medicines
    login_as(test_client, "pharmacy@example.com")

    response = add_medicine(test_client, stock=10)
    assert response.status_code == 201

    medicine = response.json()["data"]
    medicine_id = medicine["id"]

    assert medicine["name"] == "paracetamol"
    assert medicine["stock_quantity"] == 10
    assert medicine["active"] is True

    # Duplicate medicine must be rejected
    duplicate = add_medicine(test_client, stock=5)
    assert duplicate.status_code == 400

    # Add more stock
    update = test_client.patch(
        f"/api/v1/medicines/{medicine_id}/stock",
        json={"quantity_to_add": 5},
    )
    assert update.status_code == 200
    assert update.json()["data"]["stock_quantity"] == 15

    # Invalid stock update must be rejected
    invalid_update = test_client.patch(
        f"/api/v1/medicines/{medicine_id}/stock",
        json={"quantity_to_add": 0},
    )
    assert invalid_update.status_code == 400
    assert invalid_update.json()["message"] == "Input validation failed"

    # Doctor can view inventory
    login_as(test_client, "doctor1@example.com")
    inventory = test_client.get("/api/v1/medicines")
    assert inventory.status_code == 200
    assert len(inventory.json()["data"]) == 1


def test_doctor_creates_and_views_own_prescription(
    test_client: LocalASGITestClient,
):
    login_as(test_client, "pharmacy@example.com")
    medicine_response = add_medicine(test_client)
    medicine_id = medicine_response.json()["data"]["id"]

    # Doctor creates a prescription for their own visit
    login_as(test_client, "doctor1@example.com")
    response = create_prescription(test_client, medicine_id)

    assert response.status_code == 201
    prescription = response.json()["data"]

    assert prescription["visit_id"] == 1
    assert prescription["medicine_id"] == medicine_id
    assert prescription["quantity"] == 3
    assert prescription["status"] == "pending"

    prescription_id = prescription["id"]

    # Doctor can view their own prescription
    detail = test_client.get(
        f"/api/v1/prescriptions/{prescription_id}"
    )
    assert detail.status_code == 200

    # Another doctor cannot view this prescription
    login_as(test_client, "doctor2@example.com")
    forbidden = test_client.get(
        f"/api/v1/prescriptions/{prescription_id}"
    )
    assert forbidden.status_code == 403

    # Another doctor cannot prescribe for this visit
    wrong_visit = create_prescription(
        test_client,
        medicine_id,
        visit_id=1,
    )
    assert wrong_visit.status_code == 403

    # Invalid prescription status filter
    invalid_filter = test_client.get(
        "/api/v1/prescriptions?status=invalid"
    )
    assert invalid_filter.status_code == 400


def test_pharmacy_dispenses_medicine_and_notifies_doctor(
    test_client: LocalASGITestClient,
):
    login_as(test_client, "pharmacy@example.com")
    medicine_response = add_medicine(test_client, stock=10)
    medicine_id = medicine_response.json()["data"]["id"]

    login_as(test_client, "doctor1@example.com")
    prescription_response = create_prescription(
        test_client,
        medicine_id,
        quantity=3,
    )
    assert prescription_response.status_code == 201
    prescription_id = prescription_response.json()["data"]["id"]

    # Pharmacy dispenses the prescription
    login_as(test_client, "pharmacy@example.com")
    dispense_response = test_client.post(
        f"/api/v1/prescriptions/{prescription_id}/dispense"
    )

    assert dispense_response.status_code == 200
    result = dispense_response.json()["data"]

    assert result["remaining_stock"] == 7
    assert result["prescription_status"] == "dispensed"
    assert result["dispense"]["prescription_id"] == prescription_id
    assert result["dispense"]["quantity"] == 3

    # The same prescription cannot be dispensed twice
    duplicate = test_client.post(
        f"/api/v1/prescriptions/{prescription_id}/dispense"
    )
    assert duplicate.status_code == 400

    # Dispensing history contains one record
    history = test_client.get("/api/v1/dispenses")
    assert history.status_code == 200
    records = history.json()["data"]
    assert len(records) == 1
    assert records[0]["prescription_id"] == prescription_id

    # Prescribing doctor receives the notification
    login_as(test_client, "doctor1@example.com")
    notifications_response = test_client.get("/api/v1/notifications")

    assert notifications_response.status_code == 200
    notifications = notifications_response.json()["data"]

    assert len(notifications) == 1
    assert notifications[0]["event_type"] == "prescription_dispensed"
    assert notifications[0]["record_id"] == prescription_id

    # Another doctor must not receive this notification
    login_as(test_client, "doctor2@example.com")
    other_notifications = test_client.get("/api/v1/notifications")

    assert other_notifications.status_code == 200
    assert other_notifications.json()["data"] == []


def test_pharmacy_rejects_insufficient_stock(
    test_client: LocalASGITestClient,
):
    login_as(test_client, "pharmacy@example.com")
    medicine_response = add_medicine(test_client, stock=2)
    medicine_id = medicine_response.json()["data"]["id"]

    login_as(test_client, "doctor1@example.com")
    prescription_response = create_prescription(
        test_client,
        medicine_id,
        quantity=3,
    )
    assert prescription_response.status_code == 201
    prescription_id = prescription_response.json()["data"]["id"]

    login_as(test_client, "pharmacy@example.com")
    dispense_response = test_client.post(
        f"/api/v1/prescriptions/{prescription_id}/dispense"
    )

    assert dispense_response.status_code == 400
    assert "Insufficient" in dispense_response.json()["message"]

    # Prescription remains pending and no dispense record is created
    prescriptions = test_client.get("/api/v1/prescriptions")
    assert prescriptions.status_code == 200
    assert prescriptions.json()["data"][0]["status"] == "pending"

    history = test_client.get("/api/v1/dispenses")
    assert history.status_code == 200
    assert history.json()["data"] == []

    # Stock remains unchanged
    inventory = test_client.get("/api/v1/medicines")
    assert inventory.json()["data"][0]["stock_quantity"] == 2


def test_pharmacy_authorization_rules(
    test_client: LocalASGITestClient,
):
    # Unauthenticated requests are blocked
    assert test_client.get("/api/v1/medicines").status_code == 401
    assert test_client.get("/api/v1/prescriptions").status_code == 401
    assert test_client.get("/api/v1/dispenses").status_code == 401

    # Receptionist cannot access pharmacy operations
    login_as(test_client, "reception@example.com")

    assert test_client.post(
        "/api/v1/medicines",
        json={"name": "ibuprofen", "stock_quantity": 5},
    ).status_code == 403

    assert test_client.get("/api/v1/dispenses").status_code == 403

    assert test_client.post(
        "/api/v1/prescriptions/1/dispense"
    ).status_code == 403

    # Doctor can view medicines but cannot dispense
    login_as(test_client, "doctor1@example.com")

    assert test_client.get("/api/v1/medicines").status_code == 200
    assert test_client.get("/api/v1/dispenses").status_code == 403

    assert test_client.post(
        "/api/v1/prescriptions/1/dispense"
    ).status_code == 403

    # Pharmacy staff cannot create prescriptions
    login_as(test_client, "pharmacy@example.com")

    assert test_client.post(
        "/api/v1/prescriptions",
        json={
            "visit_id": 1,
            "medicine_id": 1,
            "dosage": "500mg",
            "quantity": 1,
        },
    ).status_code == 403
