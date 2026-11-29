from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import Transaction, User
from app.services.financial_service import compute_financial_summary

router = APIRouter(prefix="/api/transactions", tags=["Transactions & Dashboard"])


class TransactionCreate(BaseModel):
    tx_type: str = Field(pattern="^(income|expense|special)$")
    category: str = Field(min_length=2, max_length=64)
    special_classification: str | None = None
    amount: Decimal = Field(gt=0, le=Decimal("100000000"))
    tx_date: date = Field(default_factory=date.today)
    payment_method: str = Field(default="cash", pattern="^(cash|upi|bank|card)$")
    counterparty: str | None = Field(default=None, max_length=200)
    reference_id: str | None = Field(default=None, max_length=128)
    description: str | None = Field(default=None, max_length=500)
    source: str = Field(default="manual")
    idempotency_key: str | None = Field(default=None, max_length=64)


class TransactionUpdate(BaseModel):
    category: str | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    tx_date: date | None = None
    payment_method: str | None = None
    counterparty: str | None = None
    description: str | None = None


def _serialize_tx(tx: Transaction) -> dict:
    return {
        "id": tx.id,
        "tx_type": tx.tx_type,
        "category": tx.category,
        "special_classification": tx.special_classification,
        "amount": float(tx.amount),
        "currency": tx.currency,
        "tx_date": tx.tx_date.isoformat(),
        "payment_method": tx.payment_method,
        "counterparty": tx.counterparty,
        "reference_id": tx.reference_id,
        "description": tx.description,
        "source": tx.source,
        "evidence_status": tx.evidence_status,
        "is_voided": tx.is_voided,
        "document_id": tx.document_id,
        "created_at": tx.created_at.isoformat(),
    }


@router.get("/dashboard")
def get_dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    summary = compute_financial_summary(db, biz.id)
    recent = (
        db.query(Transaction)
        .filter(Transaction.business_id == biz.id, Transaction.is_voided == False)
        .order_by(Transaction.tx_date.desc(), Transaction.created_at.desc())
        .limit(5)
        .all()
    )
    return {
        "business": {
            "id": biz.id,
            "name": biz.name,
            "category": biz.category,
            "location": biz.location,
            "is_demo": biz.is_demo,
        },
        "summary": summary,
        "recent_transactions": [_serialize_tx(t) for t in recent],
    }


@router.get("")
def list_transactions(
    tx_type: str | None = Query(default=None),
    payment_method: str | None = Query(default=None),
    search: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    q = db.query(Transaction).filter(Transaction.business_id == biz.id, Transaction.is_voided == False)
    if tx_type:
        q = q.filter(Transaction.tx_type == tx_type)
    if payment_method:
        q = q.filter(Transaction.payment_method == payment_method)
    if search:
        like = f"%{search.strip()}%"
        q = q.filter((Transaction.category.ilike(like)) | (Transaction.description.ilike(like)) | (Transaction.counterparty.ilike(like)))
    txs = q.order_by(Transaction.tx_date.desc(), Transaction.created_at.desc()).limit(200).all()
    return [_serialize_tx(t) for t in txs]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_transaction(
    req: TransactionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)

    if req.idempotency_key:
        existing = (
            db.query(Transaction)
            .filter(Transaction.business_id == biz.id, Transaction.idempotency_key == req.idempotency_key)
            .first()
        )
        if existing:
            return _serialize_tx(existing)

    tx = Transaction(
        business_id=biz.id,
        tx_type=req.tx_type,
        category=req.category.strip(),
        special_classification=req.special_classification,
        amount=req.amount,
        tx_date=req.tx_date,
        payment_method=req.payment_method,
        counterparty=req.counterparty.strip() if req.counterparty else None,
        reference_id=req.reference_id.strip() if req.reference_id else None,
        description=req.description.strip() if req.description else None,
        source=req.source,
        evidence_status="excluded" if req.tx_type == "special" else "user_confirmed",
        idempotency_key=req.idempotency_key,
    )
    db.add(tx)
    db.commit()
    db.refresh(tx)
    log_audit(db, "transaction_created", user_id=user.id, business_id=biz.id, details={"tx_id": tx.id, "amount": float(tx.amount)})
    return _serialize_tx(tx)


@router.patch("/{tx_id}")
def update_transaction(
    tx_id: str,
    req: TransactionUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    tx = db.query(Transaction).filter(Transaction.id == tx_id, Transaction.business_id == biz.id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(tx, field, val)
    db.commit()
    db.refresh(tx)
    log_audit(db, "transaction_updated", user_id=user.id, business_id=biz.id, details={"tx_id": tx.id})
    return _serialize_tx(tx)


@router.delete("/{tx_id}")
def void_transaction(
    tx_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    tx = db.query(Transaction).filter(Transaction.id == tx_id, Transaction.business_id == biz.id).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")
    tx.is_voided = True
    db.commit()
    log_audit(db, "transaction_voided", user_id=user.id, business_id=biz.id, details={"tx_id": tx.id})
    return {"status": "voided", "id": tx.id}
