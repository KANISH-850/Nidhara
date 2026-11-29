from sqlalchemy.orm import Session
from app.models.entities import Business, Document, FinancialDossier, PendingAction, Scheme, ToolExecutionEvent, Transaction
from app.services.evidence_engine import rebuild_evidence_graph_and_income_floor
from app.services.financial_service import compute_financial_summary

ALLOWLISTED_TOOLS = {
    "get_business_profile",
    "propose_business_profile_update",
    "get_dashboard_summary",
    "propose_income_transaction",
    "propose_expense_transaction",
    "list_transactions",
    "get_document_checklist",
    "get_document_status",
    "get_evidence_summary",
    "get_income_floor",
    "find_relevant_schemes",
    "get_scheme_requirements",
    "get_credit_readiness",
    "prepare_financial_dossier",
    "get_report_status",
    "navigate_to_screen",
}


def execute_allowlisted_tool(
    db: Session,
    session_id: str,
    business_id: str,
    tool_name: str,
    args: dict,
) -> tuple[dict, PendingAction | None]:
    if tool_name not in ALLOWLISTED_TOOLS:
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="rejected", summary="Tool not allowlisted"))
        return {"error": f"Tool '{tool_name}' is not allowlisted"}, None

    biz = db.query(Business).filter(Business.id == business_id).first()
    if not biz:
        return {"error": "Business not found"}, None

    if tool_name == "get_business_profile":
        res = {"name": biz.name, "category": biz.category, "location": biz.location, "months": biz.operating_duration_months}
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Read profile for {biz.name}"))
        return res, None

    if tool_name == "get_dashboard_summary":
        fin = compute_financial_summary(db, business_id)
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary="Retrieved dashboard financial summary"))
        return fin, None

    if tool_name == "list_transactions":
        txs = db.query(Transaction).filter(Transaction.business_id == business_id, Transaction.is_voided == False).order_by(Transaction.tx_date.desc()).limit(5).all()
        res = [{"tx_type": t.tx_type, "category": t.category, "amount": float(t.amount), "date": t.tx_date.isoformat()} for t in txs]
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Listed {len(res)} recent transactions"))
        return {"transactions": res}, None

    if tool_name in ("get_evidence_summary", "get_income_floor"):
        ev = rebuild_evidence_graph_and_income_floor(db, business_id)
        res = {
            "evidence_supported_revenue": ev["evidence_supported_revenue"],
            "documented_operating_expenses": ev["documented_operating_expenses"],
            "included_events_count": len(ev["included_events"]),
            "excluded_records_count": len(ev["excluded_records"]),
            "included_events": ev["included_events"][:5],
            "excluded_records": ev["excluded_records"][:5],
        }
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Income floor ₹{ev['evidence_supported_revenue']:,.0f}"))
        return res, None

    if tool_name in ("get_document_checklist", "get_document_status"):
        docs = db.query(Document).filter(Document.business_id == business_id).all()
        res = {"total": len(docs), "confirmed": sum(1 for d in docs if d.status == "confirmed"), "types": [d.doc_type for d in docs]}
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Checked {len(docs)} documents"))
        return res, None

    if tool_name in ("find_relevant_schemes", "get_scheme_requirements"):
        schemes = db.query(Scheme).all()
        res = {"schemes": [{"name": s.name, "type": s.scheme_type, "required_docs": s.required_documents} for s in schemes]}
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Matched {len(schemes)} schemes"))
        return res, None

    if tool_name == "get_credit_readiness":
        txs = db.query(Transaction).filter(Transaction.business_id == business_id, Transaction.is_voided == False).count()
        docs = db.query(Document).filter(Document.business_id == business_id).count()
        res = {"transactions": txs, "documents": docs, "onboarding_completed": biz.onboarding_completed}
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary="Checked credit readiness"))
        return res, None

    if tool_name == "get_report_status":
        dossiers = db.query(FinancialDossier).filter(FinancialDossier.business_id == business_id).count()
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Found {dossiers} dossier(s)"))
        return {"dossier_count": dossiers}, None

    if tool_name == "navigate_to_screen":
        screen = args.get("screen", "/dashboard")
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="executed", summary=f"Navigate to {screen}"))
        return {"navigate_to": screen}, None

    # Write-proposal tools: NEVER write directly; create PendingAction
    if tool_name in ("propose_income_transaction", "propose_expense_transaction", "propose_business_profile_update", "prepare_financial_dossier"):
        pa = PendingAction(
            session_id=session_id,
            business_id=business_id,
            action_type=tool_name,
            payload_json=args,
            status="pending",
        )
        db.add(pa)
        db.flush()
        db.add(ToolExecutionEvent(session_id=session_id, tool_name=tool_name, status="proposed", summary=f"Created pending action {pa.id[:8]}"))
        return {"pending_action_id": pa.id}, pa

    return {"error": "Unhandled tool"}, None
