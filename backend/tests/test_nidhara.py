from datetime import date, timedelta
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient

from app.core.database import Base, engine
from app.main import app
from app.models.entities import Business, Transaction, User
from app.services.voice_service import parse_voice_utterance

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolate_demo_transactions():
    """Ensure demo fixture tests start clean without touching non-demo user data."""
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "demo.textiles@nidhara.local").first()
        if user:
            biz = db.query(Business).filter(Business.owner_id == user.id).first()
            if biz:
                db.query(Transaction).filter(Transaction.business_id == biz.id).delete()
                db.delete(biz)
            db.delete(user)
            db.commit()
    finally:
        db.close()
    yield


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


def test_voice_2_0_session_turn_and_confirmation():
    # Authenticate via demo mode
    r = client.post("/api/demo/start")
    assert r.status_code == 200
    cookies = r.cookies

    # 1. Capabilities
    cap = client.get("/api/voice/capabilities")
    assert cap.status_code == 200
    assert "stt" in cap.json() and "tts" in cap.json()

    # 2. Create session
    s = client.post("/api/voice/sessions", json={"preferred_language": "en"}, cookies=cookies)
    assert s.status_code == 200
    sid = s.json()["id"]

    # 3. Multi-transaction turn
    turn = client.post(
        "/api/voice/turn",
        json={"session_id": sid, "transcript": "Today I sold goods worth 5000 rupees and spent 1500 rupees on stock", "language": "en"},
        cookies=cookies,
    )
    assert turn.status_code == 200
    tdata = turn.json()
    assert tdata["state"] == "CONFIRMATION_REQUIRED"
    assert len(tdata["pending_actions"]) == 2

    # 4. Confirm first pending action & prevent duplicate confirmation
    aid = tdata["pending_actions"][0]["id"]
    c1 = client.post(f"/api/voice/actions/{aid}/confirm", json={}, cookies=cookies)
    assert c1.status_code == 200
    assert c1.json()["status"] == "confirmed"

    c2 = client.post(f"/api/voice/actions/{aid}/confirm", json={}, cookies=cookies)
    assert c2.status_code == 409

    # 5. Voice-accessible EvidenceGraph explanation
    ev_turn = client.post(
        "/api/voice/turn",
        json={"session_id": sid, "transcript": "Why does Nidhara show only 5000 rupees when I uploaded three records?", "language": "en"},
        cookies=cookies,
    )
    assert ev_turn.status_code == 200
    assert "deduplicates" in ev_turn.json()["reply_text"].lower()

    # 6. Synthesize & LiveKit 503 check
    tts = client.post("/api/voice/synthesize", json={"text": "Your income floor is 7000 rupees", "language": "en"}, cookies=cookies)
    assert tts.status_code == 200
    assert tts.json()["provider"] in ("sarvam", "browser", "none")

    lk = client.post("/api/voice/realtime/token", cookies=cookies)
    assert lk.status_code in (200, 503)


def test_indian_number_expressions_and_correction():
    assert parse_voice_utterance("Sold goods for half a lakh", "en").proposals[0].amount == 50000.0
    assert parse_voice_utterance("ஒரு லட்சம் ரூபாய் விற்பனை", "ta").proposals[0].amount == 100000.0
    assert parse_voice_utterance("डेढ़ लाख रुपये की बिक्री", "hi").proposals[0].amount == 150000.0

    r = client.post("/api/demo/start")
    cookies = r.cookies
    sid = client.post("/api/voice/sessions", json={"preferred_language": "en"}, cookies=cookies).json()["id"]
    t1 = client.post("/api/voice/turn", json={"session_id": sid, "transcript": "Today I earned 5000 rupees", "language": "en"}, cookies=cookies).json()
    assert t1["pending_actions"][0]["payload"]["amount"] == 5000.0
    t2 = client.post("/api/voice/turn", json={"session_id": sid, "transcript": "Actually make it 5500", "language": "en"}, cookies=cookies).json()
    assert t2["pending_actions"][0]["payload"]["amount"] == 5500.0


def test_structured_ocr_extraction():
    from app.services.ocr_service import extract_fields_from_text
    sample = "Sri Murugan Textiles\nGSTIN: 33AABCU9603R1ZM\nInvoice No: INV-2026-09\nCotton Yarn 2 x 500 1000\nTotal: 1000"
    fields = extract_fields_from_text(sample, "receipt")
    assert fields["gstin"] == "33AABCU9603R1ZM"
    assert fields["invoice_number"] == "INV-2026-09"
    assert fields["document_total"] == 1000.0
    assert len(fields["line_items"]) == 1
    assert fields["line_items"][0]["description"] == "Cotton Yarn"
