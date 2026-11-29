from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import log_audit, require_admin_or_reviewer
from app.models.entities import (
    AgentRun,
    AuditLog,
    Business,
    Document,
    FinancialDossier,
    Transaction,
    User,
    VerificationDecision,
)

router = APIRouter(prefix="/api/admin", tags=["Administrator & Reviewer Portal"])


class ReviewDecisionRequest(BaseModel):
    target_type: str
    target_id: str
    decision: str
    justification: str


@router.get("/stats")
def get_admin_stats(admin: User = Depends(require_admin_or_reviewer), db: Session = Depends(get_db)):
    return {
        "total_businesses": db.query(Business).count(),
        "total_documents": db.query(Document).count(),
        "pending_documents": db.query(Document).filter(Document.status == "processed").count(),
        "total_transactions": db.query(Transaction).filter(Transaction.is_voided == False).count(),
        "total_dossiers": db.query(FinancialDossier).count(),
        "failed_agent_runs": db.query(AgentRun).filter(AgentRun.status == "failed").count(),
    }


@router.get("/businesses")
def list_all_businesses(admin: User = Depends(require_admin_or_reviewer), db: Session = Depends(get_db)):
    businesses = db.query(Business).order_by(Business.created_at.desc()).limit(100).all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "category": b.category,
            "location": b.location,
            "is_demo": b.is_demo,
            "onboarding_completed": b.onboarding_completed,
            "created_at": b.created_at.isoformat(),
        }
        for b in businesses
    ]


@router.get("/audit-logs")
def list_audit_logs(admin: User = Depends(require_admin_or_reviewer), db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(100).all()
    return [
        {
            "id": l.id,
            "action": l.action,
            "user_id": l.user_id,
            "business_id": l.business_id,
            "details": l.details,
            "created_at": l.created_at.isoformat(),
        }
        for l in logs
    ]


@router.post("/review")
def record_review_decision(
    req: ReviewDecisionRequest,
    admin: User = Depends(require_admin_or_reviewer),
    db: Session = Depends(get_db),
):
    if req.target_type == "document":
        doc = db.query(Document).filter(Document.id == req.target_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        doc.status = "confirmed" if req.decision == "confirmed" else "rejected"
        doc.review_notes = req.justification
        biz_id = doc.business_id
    else:
        raise HTTPException(status_code=400, detail="Unsupported target_type")

    dec = VerificationDecision(
        business_id=biz_id,
        target_type=req.target_type,
        target_id=req.target_id,
        decision=req.decision,
        justification=req.justification,
        decided_by=admin.id,
    )
    db.add(dec)
    db.commit()
    log_audit(db, "admin_review_recorded", user_id=admin.id, business_id=biz_id, details={"target_id": req.target_id, "decision": req.decision})
    return {"status": "recorded", "decision_id": dec.id}
