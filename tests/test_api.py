from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_reports_fake_mode():
    assert client.get("/api/health").json()["mode"] == "fake"


def test_sample_runs_end_to_end():
    ids = [s["id"] for s in client.get("/api/samples").json()]
    assert ids == ["stay-expiry", "health-insurance", "fine-notice"]
    body = client.post("/api/analyze", data={"sample": "health-insurance", "language": "en"}).json()
    assert body["deadline"] == "2026-12-28" and body["amount_krw"] == 152790
    assert body["disclaimer"] and body["steps"]


def test_rejects_bad_input():
    assert client.post("/api/analyze", data={"language": "en"}).status_code == 422
    assert client.post("/api/analyze", data={"language": "xx", "text": "가"}).status_code == 422
    assert client.post("/api/analyze", data={"sample": "../../.env"}).status_code == 404
    pdf = {"file": ("a.pdf", b"%PDF", "application/pdf")}
    assert client.post("/api/analyze", files=pdf, data={"language": "en"}).status_code == 415
    unknown = {"file": ("a.png", b"\x89PNG not a sample", "image/png")}
    assert client.post("/api/analyze", files=unknown, data={"language": "en"}).status_code == 503


def test_index_served():
    assert "LetterLens" in client.get("/").text
