from datetime import date, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient

from app.main import app
from app.services.voice_service import parse_voice_utterance

client = TestClient(app)


def test_health_and_version():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    v = client.get("/api/version")
    assert v.status_code == 200
    assert v.json()["name"] == "NIDHARA"


def test_voice_deterministic_fallback():
    # English multi-clause
    res_en = parse_voice_utterance("Today I sold goods for ₹5,000 and spent ₹1,200 on stock", language="en")
    assert res_en.provider == "deterministic_fallback"
    assert len(res_en.proposals) == 2
    assert res_en.proposals[0].tx_type == "income"
    assert res_en.proposals[0].amount == 5000.0
    assert res_en.proposals[1].tx_type == "expense"
    assert res_en.proposals[1].amount == 1200.0

    # Tamil
    res_ta = parse_voice_utterance("இன்று கடையில் இரண்டாயிரம் ரூபாய் விற்பனை செய்தேன்", language="ta")
    assert len(res_ta.proposals) == 1
    assert res_ta.proposals[0].amount == 2000.0
    assert res_ta.proposals[0].tx_type == "income"


def test_demo_mode_and_income_floor_fixture():
    # Start demo mode (creates synthetic MSME with Phase 7 fixture)
    r = client.post("/api/demo/start")
    assert r.status_code == 200
    cookies = r.cookies

    # Verify Income Floor Engine equals 7000 (not 17000 or 20000)
    ev = client.get("/api/evidence/graph", cookies=cookies)
    assert ev.status_code == 200
    data = ev.json()
    assert data["evidence_supported_revenue"] == 7000.0
    assert data["documented_operating_expenses"] == 1000.0
    assert len(data["included_events"]) == 2
    assert len(data["excluded_records"]) >= 3  # 2 duplicate representations + 1 personal transfer

    # Verify ordinary MSME user cannot access admin endpoints
    adm = client.get("/api/admin/stats", cookies=cookies)
    assert adm.status_code == 403
