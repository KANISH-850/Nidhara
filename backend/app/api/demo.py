from datetime import date, timedelta
from decimal import Decimal
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.api.auth import _set_cookie, _user_response
from app.core.database import get_db
from app.core.security import create_session_token, hash_password
from app.models.entities import Business, ConsentRecord, Transaction, User
from app.services.evidence_engine import rebuild_evidence_graph_and_income_floor

router = APIRouter(prefix="/api/demo", tags=["Judge Demonstration Mode"])


@router.post("/start")
def start_demo_mode(response: Response, db: Session = Depends(get_db)):
    demo_email = "demo.textiles@nidhara.local"
    user = db.query(User).filter(User.email == demo_email).first()
    if not user:
        user = User(
            email=demo_email,
            password_hash=hash_password("demo-local-only"),
            full_name="Murugan S. (Synthetic Demo)",
            role="MSME_OWNER",
            preferred_language="en",
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    biz = db.query(Business).filter(Business.owner_id == user.id).first()
    if not biz:
        biz = Business(
            owner_id=user.id,
            name="Sri Murugan Textiles (Synthetic Demo)",
            category="Textile & Garments",
            location="Tiruppur, Tamil Nadu",
            operating_duration_months=36,
            employees_count=4,
            registration_status="udyam_registered",
            udyam_number_masked="****8421",
            gst_registered=False,
            financing_objective="working_capital",
            available_doc_types=["receipt", "upi_record", "bank_statement"],
            is_demo=True,
            onboarding_completed=True,
        )
        db.add(biz)
        db.commit()
        db.refresh(biz)

        for c_type in ("document_collection", "ai_processing"):
            db.add(ConsentRecord(user_id=user.id, business_id=biz.id, consent_type=c_type, granted=True))

        today = date.today()
        # Exact Phase 7 Acceptance Fixture:
        # 1. Invoice ₹5,000 + UPI ₹5,000 + Bank ₹5,000 -> 1 corroborated event of ₹5,000
        # 2. Cash sale ₹2,000 -> ₹2,000
        # 3. Personal transfer ₹3,000 -> excluded
        # 4. Documented expense ₹1,000 -> separate expense
        # Total Evidence-Supported Revenue = ₹7,000 (NOT ₹17,000 or ₹20,000)
        demo_txs = [
            Transaction(
                business_id=biz.id, tx_type="income", category="Product sales",
                amount=Decimal("5000.00"), tx_date=today, payment_method="cash",
                reference_id="INV-DEMO-101", description="Synthetic Demo: Wholesale saree invoice",
                source="ocr", idempotency_key="demo-inv-5000",
            ),
            Transaction(
                business_id=biz.id, tx_type="income", category="Product sales",
                amount=Decimal("5000.00"), tx_date=today, payment_method="upi",
                reference_id="INV-DEMO-101", description="Synthetic Demo: Matching UPI payment",
                source="voice", idempotency_key="demo-upi-5000",
            ),
            Transaction(
                business_id=biz.id, tx_type="income", category="Product sales",
                amount=Decimal("5000.00"), tx_date=today, payment_method="bank",
                reference_id="INV-DEMO-101", description="Synthetic Demo: Matching bank settlement",
                source="csv", idempotency_key="demo-bank-5000",
            ),
            Transaction(
                business_id=biz.id, tx_type="income", category="Product sales",
                amount=Decimal("2000.00"), tx_date=today - timedelta(days=1), payment_method="cash",
                description="Synthetic Demo: Independent cash sale",
                source="voice", idempotency_key="demo-cash-2000",
            ),
            Transaction(
                business_id=biz.id, tx_type="special", category="Personal transfer",
                special_classification="personal_transfer",
                amount=Decimal("3000.00"), tx_date=today - timedelta(days=1), payment_method="upi",
                description="Synthetic Demo: Family personal transfer (excluded from revenue)",
                source="manual", evidence_status="excluded", idempotency_key="demo-pers-3000",
            ),
            Transaction(
                business_id=biz.id, tx_type="expense", category="Inventory",
                amount=Decimal("1000.00"), tx_date=today, payment_method="cash",
                description="Synthetic Demo: Cotton yarn purchase",
                source="ocr", idempotency_key="demo-exp-1000",
            ),
        ]
        db.add_all(demo_txs)
        db.commit()
        rebuild_evidence_graph_and_income_floor(db, biz.id)

    token = create_session_token(user.id, user.role)
    _set_cookie(response, token)
    return _user_response(user, db)
