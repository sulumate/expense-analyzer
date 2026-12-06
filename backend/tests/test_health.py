from fastapi.testclient import TestClient

from app.main import app


def test_health_check_reports_service_version() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "tengewise-api",
        "version": "0.1.0",
    }

