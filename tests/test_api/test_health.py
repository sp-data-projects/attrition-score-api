from starlette.testclient import TestClient

from api.main import app


def test_health_endpoint():
    client = TestClient(app)
    resp = client.get("/health")

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["version"] == "0.1.0"
    assert data["stage"] == "test"
