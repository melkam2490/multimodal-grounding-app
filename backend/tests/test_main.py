
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200


def test_analyze_requires_image():
    response = client.post("/analyze")
    assert response.status_code == 422


def test_transcribe_requires_audio():
    response = client.post("/transcribe")
    assert response.status_code == 422
