from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import Business, ConsentRecord, User

router = APIRouter(prefix="/api/business", tags=["Business & Consent"])


class OnboardingRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    location: str = Field(min_length=2, max_length=200)
    operating_duration_months: int = Field(ge=0, le=1200, default=12)
    employees_count: int = Field(ge=1, le=500, default=1)
    registration_status: str = Field(default="informal")
    udyam_number_masked: str | None = Field(default=None, max_length=64)
    gst_registered: bool = False
    financing_objective: str = Field(default="working_capital")
    available_doc_types: list[str] = Field(default_factory=list)
    consent_document_collection: bool = True
    consent_ai_processing: bool = True
    consent_external_ai: bool = False


def get_user_business(user: User, db: Session) -> Business:
    biz = db.query(Business).filter(Business.owner_id == user.id).first()
    if not biz:
        raise HTTPException(status_code=404, detail="Business profile not found. Please complete onboarding.")
    return biz


@router.post("/onboarding")
def complete_onboarding(
    req: OnboardingRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = db.query(Business).filter(Business.owner_id == user.id).first()
    masked_udyam = None
    if req.udyam_number_masked:
        raw = req.udyam_number_masked.strip()
        masked_udyam = f"****{raw[-4:]}" if len(raw) > 4 else "****"

    if not biz:
        biz = Business(
            owner_id=user.id,
            name=req.name.strip(),
            category=req.category.strip(),
            location=req.location.strip(),
            operating_duration_months=req.operating_duration_months,
            employees_count=req.employees_count,
            registration_status=req.registration_status,
            udyam_number_masked=masked_udyam,
            gst_registered=req.gst_registered,
            financing_objective=req.financing_objective,
            available_doc_types=req.available_doc_types,
            onboarding_completed=True,
        )
        db.add(biz)
        db.commit()
        db.refresh(biz)
    else:
        biz.name = req.name.strip()
        biz.category = req.category.strip()
        biz.location = req.location.strip()
        biz.operating_duration_months = req.operating_duration_months
        biz.employees_count = req.employees_count
        biz.registration_status = req.registration_status
        biz.udyam_number_masked = masked_udyam
        biz.gst_registered = req.gst_registered
        biz.financing_objective = req.financing_objective
        biz.available_doc_types = req.available_doc_types
        biz.onboarding_completed = True
        db.commit()
        db.refresh(biz)

    # Record consents
    for c_type, granted in [
        ("document_collection", req.consent_document_collection),
        ("ai_processing", req.consent_ai_processing),
        ("external_ai", req.consent_external_ai),
    ]:
        existing_c = (
            db.query(ConsentRecord)
            .filter(ConsentRecord.business_id == biz.id, ConsentRecord.consent_type == c_type)
            .first()
        )
        if existing_c:
            existing_c.granted = granted
            existing_c.withdrawn_at = None if granted else datetime.utcnow()
        else:
            db.add(
                ConsentRecord(
                    user_id=user.id,
                    business_id=biz.id,
                    consent_type=c_type,
                    granted=granted,
                    withdrawn_at=None if granted else datetime.utcnow(),
                )
            )
    db.commit()
    log_audit(db, "business_onboarding_completed", user_id=user.id, business_id=biz.id)
    return {
        "id": biz.id,
        "name": biz.name,
        "category": biz.category,
        "location": biz.location,
        "onboarding_completed": biz.onboarding_completed,
    }


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    consents = db.query(ConsentRecord).filter(ConsentRecord.business_id == biz.id).all()
    return {
        "id": biz.id,
        "name": biz.name,
        "category": biz.category,
        "location": biz.location,
        "operating_duration_months": biz.operating_duration_months,
        "employees_count": biz.employees_count,
        "registration_status": biz.registration_status,
        "udyam_number_masked": biz.udyam_number_masked,
        "gst_registered": biz.gst_registered,
        "financing_objective": biz.financing_objective,
        "available_doc_types": biz.available_doc_types,
        "is_demo": biz.is_demo,
        "onboarding_completed": biz.onboarding_completed,
        "consents": [
            {
                "consent_type": c.consent_type,
                "granted": c.granted,
                "granted_at": c.granted_at.isoformat(),
                "withdrawn_at": c.withdrawn_at.isoformat() if c.withdrawn_at else None,
            }
            for c in consents
        ],
    }


@router.post("/consent/{consent_type}")
def update_consent(
    consent_type: str,
    granted: bool,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if consent_type not in ("document_collection", "ai_processing", "external_ai"):
        raise HTTPException(status_code=400, detail="Invalid consent type")
    biz = get_user_business(user, db)
    rec = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.business_id == biz.id, ConsentRecord.consent_type == consent_type)
        .first()
    )
    if not rec:
        rec = ConsentRecord(user_id=user.id, business_id=biz.id, consent_type=consent_type, granted=granted)
        db.add(rec)
    else:
        rec.granted = granted
        rec.withdrawn_at = None if granted else datetime.utcnow()
    db.commit()
    log_audit(db, f"consent_{'granted' if granted else 'withdrawn'}", user_id=user.id, business_id=biz.id, details={"consent_type": consent_type})
    return {"consent_type": consent_type, "granted": rec.granted}
