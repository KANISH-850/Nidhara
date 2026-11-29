from datetime import date
from decimal import Decimal
import uuid
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import ConsentRecord, Transaction, User
from app.services.voice_service import ProposedTransaction, parse_voice_utterance

router = APIRouter(prefix="/api/voice", tags=["Multilingual Voice AI"])


class VoiceInterpretRequest(BaseModel):
    transcript: str
    language: str = "en"


class VoiceConfirmRequest(BaseModel):
    proposals: list[ProposedTransaction]


@router.post("/interpret")
def interpret_voice(
    req: VoiceInterpretRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    ext_consent = (
        db.query(ConsentRecord)
        .filter(
            ConsentRecord.business_id == biz.id,
            ConsentRecord.consent_type == "external_ai",
            ConsentRecord.granted == True,
        )
        .first()
    )
    result = parse_voice_utterance(
        req.transcript,
        language=req.language or user.preferred_language,
        allow_external_ai=bool(ext_consent),
    )
    return result.model_dump()


@router.post("/confirm")
def confirm_voice_transactions(
    req: VoiceConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    saved = []
    for p in req.proposals:
        tx = Transaction(
            business_id=biz.id,
            tx_type=p.tx_type,
            category=p.category,
            amount=Decimal(str(p.amount)),
            tx_date=date.fromisoformat(p.tx_date),
            payment_method=p.payment_method,
            description=p.description,
            source="voice",
            evidence_status="user_confirmed",
            idempotency_key=f"voice-{uuid.uuid4().hex[:12]}",
        )
        db.add(tx)
        db.flush()
        saved.append({"id": tx.id, "amount": float(tx.amount), "tx_type": tx.tx_type, "category": tx.category})
    db.commit()
    log_audit(db, "voice_transactions_confirmed", user_id=user.id, business_id=biz.id, details={"count": len(saved)})
    return {"saved_count": len(saved), "transactions": saved}
