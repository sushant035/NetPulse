from fastapi.testclient import TestClient

from app.main import app


def test_full_swagger_flow():
    with TestClient(app) as client:
        registered = client.post("/devices", json={
            "device_id": "RTR-101",
            "name": "Branch Router",
            "device_type": "router",
            "ip_address": "192.168.10.1",
            "status": "online",
        })
        assert registered.status_code == 201

        offline = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert offline.status_code == 200
        repeated = client.patch("/devices/RTR-101/status", json={"status": "offline"})
        assert repeated.status_code == 200

        alerts = client.get("/alerts")
        assert alerts.status_code == 200
        assert len(alerts.json()) == 1

        duplicate = client.post("/devices", json={
            "device_id": "RTR-101",
            "name": "Duplicate",
            "device_type": "router",
            "ip_address": "192.168.10.2",
        })
        assert duplicate.status_code == 409


def test_openapi_contract():
    with TestClient(app) as client:
        response = client.get("/openapi.json")
        assert response.status_code == 200
        paths = response.json()["paths"]
        assert "/health" in paths
        assert "/devices" in paths
        assert "/devices/{device_id}" in paths
        assert "/devices/{device_id}/status" in paths
        assert "/alerts" in paths
