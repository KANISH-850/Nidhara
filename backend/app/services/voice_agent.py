from datetime import datetime
from sqlalchemy.orm import Session

from app.models.entities import ConsentRecord, ConversationMessage, PendingAction, VoiceSession
from app.services.voice_service import parse_voice_utterance
from app.services.voice_tools import execute_allowlisted_tool


def process_voice_turn(
    db: Session,
    session: VoiceSession,
    transcript: str,
    language: str | None = None,
) -> dict:
    lang = language or session.preferred_language or "en"
    cleaned = transcript.strip()
    if not cleaned:
        return {
            "session_id": session.id,
            "state": "ERROR",
            "reply_text": "Empty input received.",
            "pending_actions": [],
            "provider": "deterministic_fallback",
        }

    session.state = "UNDERSTANDING"
    db.add(ConversationMessage(session_id=session.id, role="user", content=cleaned, language=lang))
    db.flush()

    ext_consent = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.business_id == session.business_id,
            ConsentRecord.consent_type == "external_ai",
            ConsentRecord.granted == True,
        )
        .first()
    )

    lower = cleaned.lower()
    created_actions: list[PendingAction] = []
    reply_text = ""
    provider = "deterministic_fallback"

    # 0. Pending action amount correction (e.g. "Actually make it 5500")
    if any(k in lower for k in ["make it", "change to", "actually", "instead"]):
        import re
        m = re.search(r"(\d[\d,]*(?:\.\d{1,2})?)", cleaned)
        latest_pa = (
            db.query(PendingAction)
            .filter(PendingAction.session_id == session.id, PendingAction.status == "pending")
            .order_by(PendingAction.created_at.desc())
            .first()
        )
        if m and latest_pa:
            new_amt = float(m.group(1).replace(",", ""))
            updated_payload = dict(latest_pa.payload_json)
            updated_payload["amount"] = new_amt
            latest_pa.payload_json = updated_payload
            db.flush()
            created_actions.append(latest_pa)
            reply_text = f"Updated the pending amount to ₹{new_amt:,.0f}. Please confirm to save."
            session.state = "CONFIRMATION_REQUIRED"

    # 1. Verification / EvidenceGraph explanation queries
    if any(k in lower for k in ["why", "duplicate", "evidence", "floor", "corroborat", "ஆதாரம்", "क्यों"]):
        tool_res, _ = execute_allowlisted_tool(db, session.id, session.business_id, "get_income_floor", {})
        rev = tool_res.get("evidence_supported_revenue", 0)
        ex_count = tool_res.get("excluded_records_count", 0)
        reply_text = (
            f"Your Evidence-Supported Income Floor is ₹{rev:,.0f}. "
            f"NIDHARA deduplicates matching records (such as an invoice, UPI, and bank entry for the same sale) "
            f"and excluded {ex_count} duplicate or non-business record(s) so revenue is never double-counted."
        )
        session.state = "SPEAKING"

    # 2. Dashboard / Summary queries
    elif any(k in lower for k in ["summary", "income", "expense", "cash flow", "how much", "வருமானம்", "आय"]):
        if not any(ch.isdigit() for ch in cleaned):
            fin, _ = execute_allowlisted_tool(db, session.id, session.business_id, "get_dashboard_summary", {})
            reply_text = (
                f"Recorded business revenue is ₹{fin['recorded_business_revenue']:,.0f}, "
                f"expenses are ₹{fin['recorded_business_expenses']:,.0f}, "
                f"and net cash flow is ₹{fin['recorded_net_cash_flow']:,.0f}."
            )
            session.state = "SPEAKING"

    # 3. Scheme & Readiness queries
    if not reply_text and any(k in lower for k in ["scheme", "loan", "mudra", "pmegp", "readiness", "திட்டம்", "योजना"]):
        sch, _ = execute_allowlisted_tool(db, session.id, session.business_id, "find_relevant_schemes", {})
        names = ", ".join(s["name"] for s in sch.get("schemes", [])[:3])
        reply_text = f"Relevant government schemes for your business include: {names}. Check the Schemes tab for required documents."
        session.state = "SPEAKING"

    # 4. Transaction extraction (Intake Agent -> PendingAction proposals)
    if not reply_text:
        parsed = parse_voice_utterance(cleaned, language=lang, allow_external_ai=bool(ext_consent))
        provider = parsed.provider
        reply_text = parsed.reply_text
        if parsed.proposals:
            for p in parsed.proposals:
                tool_name = "propose_income_transaction" if p.tx_type == "income" else "propose_expense_transaction"
                _, pa = execute_allowlisted_tool(
                    db,
                    session.id,
                    session.business_id,
                    tool_name,
                    p.model_dump(),
                )
                if pa:
                    created_actions.append(pa)
            session.state = "CONFIRMATION_REQUIRED"
        else:
            session.state = "SPEAKING"

    db.add(ConversationMessage(session_id=session.id, role="assistant", content=reply_text, language=lang, provider=provider))
    session.updated_at = datetime.utcnow()
    db.commit()

    return {
        "session_id": session.id,
        "state": session.state,
        "reply_text": reply_text,
        "provider": provider,
        "pending_actions": [
            {
                "id": a.id,
                "action_type": a.action_type,
                "payload": a.payload_json,
                "status": a.status,
            }
            for a in created_actions
        ],
    }
