import os
import uuid
from datetime import date
from decimal import Decimal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.business import get_user_business
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user, log_audit
from app.models.entities import Document, Transaction, User
from app.services.ocr_service import (
    ALLOWED_EXTENSIONS,
    compute_sha256,
    process_document_bytes,
    safe_filename,
)

settings = get_settings()
router = APIRouter(prefix="/api/documents", tags=["Documents & OCR"])


class DocumentConfirmRequest(BaseModel):
    tx_type: str = "expense"
    category: str = "Inventory"
    amount: float
    tx_date: str | None = None
    payment_method: str = "cash"
    counterparty: str | None = None
    reference_id: str | None = None
    description: str | None = None


def _serialize_doc(doc: Document) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "mime_type": doc.mime_type,
        "file_size": doc.file_size,
        "doc_type": doc.doc_type,
        "status": doc.status,
        "extracted_text": doc.extracted_text,
        "extracted_fields": doc.extracted_fields,
        "is_duplicate_file": doc.is_duplicate_file,
        "review_notes": doc.review_notes,
        "created_at": doc.created_at.isoformat(),
    }


@router.get("")
def list_documents(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    biz = get_user_business(user, db)
    docs = db.query(Document).filter(Document.business_id == biz.id).order_by(Document.created_at.desc()).all()
    return [_serialize_doc(d) for d in docs]


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    doc_type: str = Form(default="receipt"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    cleaned_name = safe_filename(file.filename or "upload")
    _, ext = os.path.splitext(cleaned_name)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported file format '{ext}'. Allowed: JPG, PNG, PDF, CSV.")

    content = await file.read()
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(status_code=400, detail="File exceeds 10 MB limit")
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Empty file")

    checksum = compute_sha256(content)
    dup = db.query(Document).filter(Document.business_id == biz.id, Document.sha256_checksum == checksum).first()

    biz_dir = os.path.join(settings.upload_dir, biz.id)
    os.makedirs(biz_dir, exist_ok=True)
    stored_path = os.path.join(biz_dir, f"{uuid.uuid4().hex}_{cleaned_name}")
    with open(stored_path, "wb") as f:
        f.write(content)

    extracted_text = ""
    extracted_fields = {}
    doc_status = "processed"
    try:
        extracted_text, extracted_fields = process_document_bytes(content, ext, doc_type)
    except Exception as exc:
        doc_status = "failed"
        extracted_fields = {"error": str(exc)}

    doc = Document(
        business_id=biz.id,
        filename=cleaned_name,
        stored_path=stored_path,
        mime_type=file.content_type or "application/octet-stream",
        file_size=len(content),
        sha256_checksum=checksum,
        doc_type=doc_type,
        status=doc_status,
        extracted_text=extracted_text[:8000],
        extracted_fields=extracted_fields,
        is_duplicate_file=bool(dup),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    log_audit(db, "document_uploaded", user_id=user.id, business_id=biz.id, details={"doc_id": doc.id, "filename": cleaned_name})
    return _serialize_doc(doc)


@router.post("/{doc_id}/confirm")
def confirm_document(
    doc_id: str,
    req: DocumentConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    doc = db.query(Document).filter(Document.id == doc_id, Document.business_id == biz.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    tx_date_val = date.today()
    if req.tx_date:
        try:
            tx_date_val = date.fromisoformat(req.tx_date)
        except ValueError:
            tx_date_val = date.today()

    tx = Transaction(
        business_id=biz.id,
        tx_type=req.tx_type,
        category=req.category,
        amount=Decimal(str(req.amount)),
        tx_date=tx_date_val,
        payment_method=req.payment_method,
        counterparty=req.counterparty,
        reference_id=req.reference_id,
        description=req.description or f"From document: {doc.filename}",
        source="ocr",
        evidence_status="user_confirmed",
        document_id=doc.id,
        idempotency_key=f"doc-{doc.id}",
    )
    db.add(tx)
    doc.status = "confirmed"
    db.commit()
    log_audit(db, "document_confirmed", user_id=user.id, business_id=biz.id, details={"doc_id": doc.id, "tx_id": tx.id})
    return {"status": "confirmed", "document_id": doc.id, "transaction_id": tx.id}


@router.get("/{doc_id}/file")
def download_document_file(
    doc_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    biz = get_user_business(user, db)
    doc = db.query(Document).filter(Document.id == doc_id, Document.business_id == biz.id).first()
    if not doc or not os.path.exists(doc.stored_path):
        raise HTTPException(status_code=404, detail="Document file not found")
    return FileResponse(doc.stored_path, filename=doc.filename, media_type=doc.mime_type)
