import csv
import io
from datetime import datetime
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.api.schemes import get_readiness_and_journey, list_and_match_schemes
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import Document, FinancialDossier, Transaction, User
from app.services.evidence_engine import rebuild_evidence_graph_and_income_floor
from app.services.financial_service import compute_financial_summary

router = APIRouter(prefix="/api/dossier", tags=["Financial Dossier & Exports"])


def _build_dossier_snapshot(db: Session, user: User) -> dict:
    biz = get_user_business(user, db)
    fin = compute_financial_summary(db, biz.id)
    ev = rebuild_evidence_graph_and_income_floor(db, biz.id)
    readiness = get_readiness_and_journey(user, db)
    schemes = list_and_match_schemes(user, db)
    docs = db.query(Document).filter(Document.business_id == biz.id).all()

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "business": {
            "name": biz.name,
            "category": biz.category,
            "location": biz.location,
            "operating_duration_months": biz.operating_duration_months,
            "registration_status": biz.registration_status,
            "udyam_number_masked": biz.udyam_number_masked,
            "is_demo": biz.is_demo,
        },
        "owner_name": user.full_name,
        "financial_summary": fin,
        "income_floor": {
            "status": ev["status"],
            "evidence_supported_revenue": ev["evidence_supported_revenue"],
            "documented_operating_expenses": ev["documented_operating_expenses"],
            "included_events": ev["included_events"],
            "excluded_records": ev["excluded_records"],
            "assumptions": ev["assumptions"],
        },
        "readiness": readiness,
        "schemes": schemes,
        "documents": [
            {"id": d.id, "filename": d.filename, "doc_type": d.doc_type, "status": d.status}
            for d in docs
        ],
        "disclaimer": (
            "DISCLAIMER: This dossier is generated from user-provided and uploaded records. "
            "It is NOT an audited financial statement, government certification, or loan approval."
        ),
    }


@router.post("/generate")
def generate_dossier(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    latest = (
        db.query(FinancialDossier)
        .filter(FinancialDossier.business_id == biz.id)
        .order_by(FinancialDossier.version.desc())
        .first()
    )
    version = (latest.version + 1) if latest else 1
    snapshot = _build_dossier_snapshot(db, user)
    snapshot["version"] = version

    dossier = FinancialDossier(business_id=biz.id, version=version, snapshot_json=snapshot)
    db.add(dossier)
    db.commit()
    log_audit(db, "dossier_generated", user_id=user.id, business_id=biz.id, details={"version": version})
    return snapshot


@router.get("/latest")
def get_latest_dossier(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    latest = (
        db.query(FinancialDossier)
        .filter(FinancialDossier.business_id == biz.id)
        .order_by(FinancialDossier.version.desc())
        .first()
    )
    if latest:
        return latest.snapshot_json
    return _build_dossier_snapshot(db, user)


@router.get("/export/csv")
def export_transactions_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    txs = db.query(Transaction).filter(Transaction.business_id == biz.id, Transaction.is_voided == False).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Date", "Type", "Category", "Amount (INR)", "Payment Method", "Source", "Evidence Status", "Description"])
    for t in txs:
        writer.writerow([t.id, t.tx_date.isoformat(), t.tx_type, t.category, str(t.amount), t.payment_method, t.source, t.evidence_status, t.description or ""])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="nidhara_{biz.id[:8]}_transactions.csv"'},
    )


@router.get("/export/pdf")
def export_dossier_pdf(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    snapshot = _build_dossier_snapshot(db, user)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(40, y, "NIDHARA — MSME Financial Evidence Dossier")
    y -= 22
    c.setFont("Helvetica", 10)
    c.drawString(40, y, f"Business: {snapshot['business']['name']} ({snapshot['business']['category']}) | Location: {snapshot['business']['location']}")
    y -= 16
    c.drawString(40, y, f"Owner: {snapshot['owner_name']} | Generated: {snapshot['generated_at'][:19]} UTC")
    y -= 24

    fin = snapshot["financial_summary"]
    inc = snapshot["income_floor"]
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "1. Financial & Evidence Summary")
    y -= 18
    c.setFont("Helvetica", 10)
    lines = [
        f"Recorded Business Revenue: INR {fin['recorded_business_revenue']:,.2f}",
        f"Recorded Business Expenses: INR {fin['recorded_business_expenses']:,.2f}",
        f"Business Operating Result: INR {fin['business_operating_result']:,.2f}",
        f"Recorded Net Cash Flow: INR {fin['recorded_net_cash_flow']:,.2f}",
        f"Evidence-Supported Income Floor: INR {inc['evidence_supported_revenue']:,.2f} ({inc['status']})",
        f"Credit Readiness Indicator: {snapshot['readiness']['readiness_score']}%",
    ]
    for ln in lines:
        c.drawString(50, y, ln)
        y -= 15

    y -= 10
    c.setFont("Helvetica-Bold", 12)
    c.drawString(40, y, "2. Included Economic Events (Deduplicated)")
    y -= 18
    c.setFont("Helvetica", 9)
    for ev in inc["included_events"][:10]:
        c.drawString(50, y, f"- {ev['event_date']} | INR {ev['canonical_amount']:,.2f} | {ev['corroboration_status']} ({ev['supporting_sources_count']} source(s))")
        y -= 14
        if y < 90:
            c.showPage()
            y = height - 50

    y -= 12
    c.setFont("Helvetica-Bold", 9)
    c.drawString(40, max(50, y), snapshot["disclaimer"][:110])
    c.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="nidhara_financial_dossier.pdf"'},
    )
