from fastapi.testclient import TestClient


def test_health_check_reports_service_version(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "tengewise-api",
        "version": "0.1.0",
    }
