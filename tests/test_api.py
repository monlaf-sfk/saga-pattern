from fastapi.testclient import TestClient

from app import app

client = TestClient(app)

PAYLOAD = {
    "order_id": "ORD-99",
    "user_id": "USR-1",
    "items": [{"sku": "WIDGET-A", "qty": 2}],
    "amount": 49.99,
    "address": "123 Main St",
}


def test_checkout_success():
    resp = client.post("/checkout", json=PAYLOAD)
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["payment_id"] == "PAY-ORD-99"
    assert body["tracking_number"] == "TRACK-ORD-99"


def test_checkout_invalid_method():
    resp = client.get("/checkout")
    assert resp.status_code == 405
