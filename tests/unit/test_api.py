from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    reponse = client.get("/health")
    assert reponse.status_code == 200
    assert reponse.json() == {"status": "ok"}


def test_routes_montees():
    chemins = set(client.get("/openapi.json").json()["paths"])
    for attendu in ["/enroll", "/challenge", "/verify", "/logs", "/employe/{employe_id}"]:
        assert attendu in chemins
