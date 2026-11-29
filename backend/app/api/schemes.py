from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.entities import (
    ConsentRecord,
    Document,
    EconomicEvent,
    FinancialDossier,
    Scheme,
    Transaction,
    User,
)

router = APIRouter(prefix="/api/schemes", tags=["Schemes & Credit Journey"])

DEFAULT_SCHEMES = [
    {
        "code": "PM_MUDRA",
        "name": "Pradhan Mantri MUDRA Yojana (PMMY)",
        "administering_org": "MUDRA / Ministry of Finance, Govt. of India",
        "scheme_type": "loan_scheme",
        "purpose": "Collateral-free institutional credit for non-corporate, non-farm small/micro enterprises.",
        "applicant_categories": ["retail", "textile", "kirana", "service", "manufacturing", "trading"],
        "required_documents": ["receipt", "bank_statement", "udyam_certificate"],
        "eligibility_rules": {"min_months": 0},
        "official_url": "https://www.mudra.org.in/",
        "rule_version": "1.0",
    },
    {
        "code": "PMEGP",
        "name": "Prime Minister's Employment Generation Programme (PMEGP)",
        "administering_org": "KVIC / Ministry of MSME, Govt. of India",
        "scheme_type": "loan_scheme",
        "purpose": "Credit-linked subsidy programme for setting up new micro-enterprises in non-farm sector.",
        "applicant_categories": ["manufacturing", "textile", "service", "tailoring"],
        "required_documents": ["receipt", "sales_invoice", "udyam_certificate"],
        "eligibility_rules": {"min_months": 0},
        "official_url": "https://www.kviconline.gov.pk/pmegpeportal/" if False else "https://www.kviconline.gov.in/pmegpeportal/",
        "rule_version": "1.0",
    },
    {
        "code": "CGTMSE",
        "name": "Credit Guarantee Fund Trust for Micro and Small Enterprises (CGTMSE)",
        "administering_org": "SIDBI & Ministry of MSME",
        "scheme_type": "guarantee_mechanism",
        "purpose": "Credit guarantee cover to banks/NBFCs for collateral-free lending to MSEs.",
        "applicant_categories": ["retail", "textile", "manufacturing", "service", "kirana"],
        "required_documents": ["bank_statement", "sales_invoice", "udyam_certificate"],
        "eligibility_rules": {"min_months": 6},
        "official_url": "https://www.cgtmse.in/",
        "rule_version": "1.0",
    },
    {
        "code": "JANSAMARTH",
        "name": "JanSamarth National Portal for Credit-Linked Govt. Schemes",
        "administering_org": "Ministry of Finance, Govt. of India",
        "scheme_type": "portal",
        "purpose": "Single digital discovery and application portal linking MSMEs to government-sponsored credit schemes.",
        "applicant_categories": ["retail", "textile", "kirana", "service", "manufacturing", "trading"],
        "required_documents": ["bank_statement", "receipt"],
        "eligibility_rules": {"min_months": 0},
        "official_url": "https://www.jansamarth.in/",
        "rule_version": "1.0",
    },
]


def ensure_schemes_seeded(db: Session):
    if db.query(Scheme).count() == 0:
        for s in DEFAULT_SCHEMES:
            db.add(Scheme(**s, last_verified_date=date.today(), verification_status="verified"))
        db.commit()


@router.get("")
def list_and_match_schemes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ensure_schemes_seeded(db)
    biz = get_user_business(user, db)
    schemes = db.query(Scheme).all()
    uploaded_types = {d.doc_type for d in db.query(Document).filter(Document.business_id == biz.id).all()}
    if biz.udyam_number_masked:
        uploaded_types.add("udyam_certificate")

    results = []
    for s in schemes:
        missing_docs = [doc for doc in s.required_documents if doc not in uploaded_types]
        satisfied = [doc for doc in s.required_documents if doc in uploaded_types]
        cat_match = any(c in biz.category.lower() for c in s.applicant_categories) or "all" in s.applicant_categories
        status = "potentially_relevant" if cat_match and len(missing_docs) == 0 else "manual_review_required"
        results.append({
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "administering_org": s.administering_org,
            "scheme_type": s.scheme_type,
            "purpose": s.purpose,
            "official_url": s.official_url,
            "rule_version": s.rule_version,
            "last_verified_date": s.last_verified_date.isoformat(),
            "match_status": status,
            "satisfied_documents": satisfied,
            "missing_documents": missing_docs,
        })
    return results


@router.get("/readiness")
def get_readiness_and_journey(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    consents = db.query(ConsentRecord).filter(ConsentRecord.business_id == biz.id, ConsentRecord.granted == True).count()
    docs = db.query(Document).filter(Document.business_id == biz.id).count()
    confirmed_docs = db.query(Document).filter(Document.business_id == biz.id, Document.status == "confirmed").count()
    txs = db.query(Transaction).filter(Transaction.business_id == biz.id, Transaction.is_voided == False).count()
    corroborated = db.query(EconomicEvent).filter(EconomicEvent.business_id == biz.id, EconomicEvent.corroboration_status == "corroborated").count()
    dossiers = db.query(FinancialDossier).filter(FinancialDossier.business_id == biz.id).count()

    # Explainable readiness weights (total 100)
    score = 0
    if biz.onboarding_completed:
        score += 20
    if consents >= 1:
        score += 15
    if docs >= 1:
        score += 15
    if confirmed_docs >= 1:
        score += 15
    if txs >= 2:
        score += 15
    if corroborated >= 1:
        score += 10
    if dossiers >= 1:
        score += 10

    stages = [
        {"stage": 1, "title": "Profile & Consent", "completed": biz.onboarding_completed and consents >= 1},
        {"stage": 2, "title": "Document Collection", "completed": docs >= 1},
        {"stage": 3, "title": "Evidence Reconstruction", "completed": txs >= 1},
        {"stage": 4, "title": "Income Assessment", "completed": corroborated >= 1 or txs >= 2},
        {"stage": 5, "title": "Final Dossier", "completed": dossiers >= 1},
    ]

    return {
        "readiness_score": score,
        "note": "Preparation-completeness indicator based on stored records, not a credit bureau score or loan approval.",
        "stages": stages,
    }
