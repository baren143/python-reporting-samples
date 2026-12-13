from fastapi.testclient import TestClient
from app import app
c = TestClient(app)

def test_health():
    assert c.get("/health").json()["status"] == "ok"

def test_summary_range():
    r = c.get("/summary", params={"start": "2026-12-01", "end": "2026-12-07"}).json()
    assert r["from"] == "2026-12-01" and r["to"] == "2026-12-07" and r["revenue"] > 0

def test_daily_missing():
    assert c.get("/daily/2025-01-01").status_code == 404
