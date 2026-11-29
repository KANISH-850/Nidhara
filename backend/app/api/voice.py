from datetime import date, datetime
from decimal import Decimal
import uuid
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import (
    ConsentRecord,
    ConversationMessage,
    PendingAction,
    Transaction,
    User,
    VoiceSession,
)
from app.services.stt_service import get_stt_capabilities, transcribe_audio
from app.services.tts_service import get_tts_capabilities, synthesize_speech
from app.services.voice_agent import process_voice_turn
from app.services.voice_service import ProposedTransaction, parse_voice_utterance

settings = get_settings()
router = APIRouter(prefix="/api/voice", tags=["Multilingual Voice AI"])


class VoiceInterpretRequest(BaseModel):
    transcript: str
    language: str = "en"


class VoiceConfirmRequest(BaseModel):
    proposals: list[ProposedTransaction]


class SessionCreateRequest(BaseModel):
    preferred_language: str = "en"


class VoiceTurnRequest(BaseModel):
    session_id: str
    transcript: str
    language: str | None = None


class SynthesizeRequest(BaseModel):
    text: str
    language: str = "en"


class ActionConfirmEditRequest(BaseModel):
    amount: float | None = None
    category: str | None = None
    payment_method: str | None = None
    description: str | None = None


@router.get("/capabilities")
def voice_capabilities():
    return {
        "stt": get_stt_capabilities(),
        "tts": get_tts_capabilities(),
        "gemini_configured": bool(settings.gemini_api_key),
        "livekit_configured": bool(settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret),
    }


@router.post("/sessions")
def create_voice_session(
    req: SessionCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    sess = VoiceSession(
        user_id=user.id,
        business_id=biz.id,
        preferred_language=req.preferred_language or user.preferred_language,
        state="IDLE",
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return {
        "id": sess.id,
        "state": sess.state,
        "preferred_language": sess.preferred_language,
        "created_at": sess.created_at.isoformat(),
    }


@router.get("/sessions/{session_id}")
def get_voice_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    sess = db.query(VoiceSession).filter(VoiceSession.id == session_id, VoiceSession.business_id == biz.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Voice session not found")
    msgs = db.query(ConversationMessage).filter(ConversationMessage.session_id == sess.id).order_by(ConversationMessage.created_at.asc()).all()
    actions = db.query(PendingAction).filter(PendingAction.session_id == sess.id, PendingAction.status == "pending").all()
    return {
        "id": sess.id,
        "state": sess.state,
        "preferred_language": sess.preferred_language,
        "messages": [{"id": m.id, "role": m.role, "content": m.content, "language": m.language} for m in msgs],
        "pending_actions": [{"id": a.id, "action_type": a.action_type, "payload": a.payload_json, "status": a.status} for a in actions],
    }


@router.post("/transcribe")
async def transcribe_voice_audio(
    file: UploadFile = File(...),
    language: str = Form(default="auto"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_user_business(user, db)
    audio_bytes = await file.read()
    try:
        res = await transcribe_audio(audio_bytes, file.filename or "audio.webm", file.content_type or "audio/webm", language)
        return res.model_dump()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@router.post("/turn")
def voice_turn(
    req: VoiceTurnRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    sess = db.query(VoiceSession).filter(VoiceSession.id == req.session_id, VoiceSession.business_id == biz.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Voice session not found")
    return process_voice_turn(db, sess, req.transcript, req.language)


@router.post("/synthesize")
async def synthesize_voice(
    req: SynthesizeRequest,
    user: User = Depends(get_current_user),
):
    res = await synthesize_speech(req.text, req.language or user.preferred_language)
    return res.model_dump()


@router.post("/actions/{action_id}/confirm")
def confirm_pending_action(
    action_id: str,
    edits: ActionConfirmEditRequest | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    pa = db.query(PendingAction).filter(PendingAction.id == action_id, PendingAction.business_id == biz.id).first()
    if not pa:
        raise HTTPException(status_code=404, detail="Pending action not found")
    if pa.status != "pending":
        raise HTTPException(status_code=409, detail=f"Action already {pa.status}")

    payload = dict(pa.payload_json)
    if edits:
        if edits.amount is not None:
            payload["amount"] = edits.amount
        if edits.category is not None:
            payload["category"] = edits.category
        if edits.payment_method is not None:
            payload["payment_method"] = edits.payment_method
        if edits.description is not None:
            payload["description"] = edits.description

    amt = Decimal(str(payload.get("amount", 0)))
    if amt <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than 0")

    tx_type = "income" if pa.action_type == "propose_income_transaction" else "expense"
    tx = Transaction(
        business_id=biz.id,
        tx_type=tx_type,
        category=payload.get("category", "Product sales" if tx_type == "income" else "Inventory"),
        amount=amt,
        tx_date=date.fromisoformat(payload.get("tx_date", date.today().isoformat())),
        payment_method=payload.get("payment_method", "cash"),
        description=payload.get("description", "Confirmed via Voice Agent"),
        source="voice",
        evidence_status="user_confirmed",
        idempotency_key=f"va-{pa.id}",
    )
    db.add(tx)
    pa.status = "confirmed"
    pa.resolved_at = datetime.utcnow()
    db.commit()
    log_audit(db, "voice_action_confirmed", user_id=user.id, business_id=biz.id, details={"action_id": pa.id, "tx_id": tx.id})
    return {"status": "confirmed", "transaction_id": tx.id, "amount": float(tx.amount)}


@router.post("/actions/{action_id}/cancel")
def cancel_pending_action(
    action_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    pa = db.query(PendingAction).filter(PendingAction.id == action_id, PendingAction.business_id == biz.id).first()
    if not pa:
        raise HTTPException(status_code=404, detail="Pending action not found")
    if pa.status != "pending":
        return {"status": pa.status}
    pa.status = "cancelled"
    pa.resolved_at = datetime.utcnow()
    db.commit()
    return {"status": "cancelled", "action_id": pa.id}


@router.post("/realtime/token")
def get_realtime_token(
    session_id: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not (settings.livekit_enabled and settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret):
        raise HTTPException(status_code=503, detail="LiveKit real-time voice is not configured. Use push-to-talk mode.")
    biz = get_user_business(user, db)
    if session_id:
        sess = db.query(VoiceSession).filter(VoiceSession.id == session_id, VoiceSession.business_id == biz.id).first()
        if not sess:
            raise HTTPException(status_code=403, detail="Unauthorized voice session")
    import time, jwt as pyjwt
    now = int(time.time())
    room_name = f"nidhara-{biz.id[:8]}-{session_id[:8] if session_id else 'live'}"
    claims = {
        "iss": settings.livekit_api_key,
        "sub": user.id,
        "nbf": now,
        "exp": now + 900,  # 15-minute short-lived token
        "video": {"room": room_name, "roomJoin": True, "canPublish": True, "canSubscribe": True},
    }
    token = pyjwt.encode(claims, settings.livekit_api_secret, algorithm="HS256")
    return {
        "livekit_url": settings.livekit_url,
        "room_name": room_name,
        "agent_name": "nidhara-voice-agent",
        "token": token,
        "expires_in": 900,
    }


# Backward-compatible endpoints
@router.post("/interpret")
def interpret_voice(
    req: VoiceInterpretRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    ext_consent = (
        db.query(ConsentRecord)
        .filter(ConsentRecord.business_id == biz.id, ConsentRecord.consent_type == "external_ai", ConsentRecord.granted == True)
        .first()
    )
    result = parse_voice_utterance(req.transcript, language=req.language or user.preferred_language, allow_external_ai=bool(ext_consent))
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
