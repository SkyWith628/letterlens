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


def test_saved_answer_is_served_for_a_sample_with_today_s_day_count(tmp_path, monkeypatch):
    from datetime import date

    import app.main as main

    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setattr(main, "CACHE_DIR", empty)
    body = client.post("/api/analyze", data={"sample": "fine-notice", "language": "en"}).json()
    assert body["cached"] is False
    body.update(summary="saved from a real run", days_left=999, mode="live")
    (tmp_path / "fine-notice.vi.json").write_text(__import__("json").dumps(body), encoding="utf-8")
    monkeypatch.setattr(main, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(main, "_today", lambda: date(2027, 1, 1))
    saved = client.post("/api/analyze", data={"sample": "fine-notice", "language": "vi"}).json()
    assert saved["cached"] is True and saved["summary"] == "saved from a real run"
    assert saved["days_left"] == 7  # deadline 2027-01-08, counted from the patched today
    other = client.post("/api/analyze", data={"sample": "fine-notice", "language": "zh"}).json()
    assert other["cached"] is False


def test_daily_limit_stops_live_runs_only_after_the_limit(monkeypatch):
    import app.main as main

    monkeypatch.setenv("LETTERLENS_DAILY_LIMIT", "2")
    monkeypatch.setattr(main, "_quota", {"day": "", "used": 0})
    assert [main.take_live_slot() for _ in range(3)] == [True, True, False]
