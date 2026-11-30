import csv
import hashlib
import io
import os
import re
from datetime import date
import cv2
import numpy as np
import pytesseract
from pypdf import PdfReader

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf", ".csv"}


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def safe_filename(filename: str) -> str:
    base = os.path.basename(filename or "document")
    cleaned = re.sub(r"[^a-zA-Z0-9._-]", "_", base)
    return cleaned[:180] or "document"


def extract_fields_from_text(text: str, doc_type: str = "receipt") -> dict:
    amount = None
    # Look for total/amount patterns first, then any currency number
    total_match = re.search(
        r"(?:total|amount|grand\s*total|net\s*payable|rs\.?|₹)\s*[:\-]?\s*(\d[\d,]*(?:\.\d{1,2})?)",
        text,
        re.IGNORECASE,
    )
    if total_match:
        try:
            amount = float(total_match.group(1).replace(",", ""))
        except ValueError:
            amount = None

    inv_match = re.search(r"(?:inv(?:oice)?\s*(?:no\.?|#)?|bill\s*no\.?)\s*[:\-]?\s*([A-Z0-9\-\/]+)", text, re.IGNORECASE)
    date_match = re.search(r"(\d{4}-\d{2}-\d{2}|\d{2}[\/\-]\d{2}[\/\-]\d{4})", text)
    upi_match = re.search(r"(?:upi|utr|ref(?:erence)?)\s*(?:id|no\.?)?\s*[:\-]?\s*([A-Z0-9]{8,24})", text, re.IGNORECASE)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    merchant = lines[0][:100] if lines else None
    gstin_match = re.search(r"\b\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}Z[A-Z\d]{1}\b", text)
    tax_match = re.search(r"(?:gst|tax|cgst|sgst|igst)\s*[:\-]?\s*(?:rs\.?|₹)?\s*(\d[\d,]*(?:\.\d{1,2})?)", text, re.IGNORECASE)
    tax_amount = float(tax_match.group(1).replace(",", "")) if tax_match else None

    line_items = []
    for ln in lines:
        # Match patterns like "Cotton Yarn 2 x 500 1000" or "Fabric Roll 1500.00"
        m = re.match(r"^([A-Za-z][A-Za-z0-9\s\-]{2,40}?)\s+(\d+(?:\.\d+)?)\s*[xX*]\s*(\d[\d,]*(?:\.\d{1,2})?)\s+(\d[\d,]*(?:\.\d{1,2})?)$", ln)
        if m:
            line_items.append({
                "description": m.group(1).strip(),
                "quantity": float(m.group(2)),
                "unit_price": float(m.group(3).replace(",", "")),
                "amount": float(m.group(4).replace(",", "")),
            })

    warnings = []
    if amount is None:
        warnings.append("Total amount could not be detected; please enter manually.")
    if line_items and amount is not None:
        li_sum = round(sum(i["amount"] for i in line_items), 2)
        if abs(li_sum - amount) > 1.0:
            warnings.append(f"Line items sum (₹{li_sum}) differs from extracted total (₹{amount}).")

    return {
        "doc_type": doc_type,
        "amount": amount,
        "document_total": amount,
        "tax_amount": tax_amount,
        "gstin": gstin_match.group(0) if gstin_match else None,
        "invoice_number": inv_match.group(1) if inv_match else None,
        "document_date": date_match.group(1) if date_match else date.today().isoformat(),
        "merchant_name": merchant,
        "reference_id": upi_match.group(1) if upi_match else None,
        "payment_method": "upi" if ("upi" in text.lower() or upi_match) else "cash",
        "tx_type": "income" if doc_type in ("sales_invoice", "upi_record", "bank_statement") else "expense",
        "category": "Product sales" if doc_type in ("sales_invoice", "upi_record", "bank_statement") else "Inventory",
        "line_items": line_items,
        "extraction_warnings": warnings,
    }


def process_document_bytes(file_bytes: bytes, ext: str, doc_type: str = "receipt") -> tuple[str, dict]:
    ext = ext.lower()
    if ext in (".jpg", ".jpeg", ".png"):
        arr = np.frombuffer(file_bytes, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image file")
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.bilateralFilter(gray, 9, 75, 75)
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 2)
        text = pytesseract.image_to_string(thresh, lang="eng+tam+hin")
        return text.strip(), extract_fields_from_text(text, doc_type)

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        pages_text = [page.extract_text() or "" for page in reader.pages[:10]]
        text = "\n".join(pages_text).strip()
        return text, extract_fields_from_text(text, doc_type)

    if ext == ".csv":
        decoded = file_bytes.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(decoded))
        rows = list(reader)[:50]
        text = decoded[:4000]
        total_amt = 0.0
        for r in rows:
            for k, v in r.items():
                if k and any(w in k.lower() for w in ("amount", "total", "credit", "value")):
                    try:
                        total_amt += float(str(v).replace(",", "").replace("₹", "").strip())
                    except ValueError:
                        pass
        fields = extract_fields_from_text(text, doc_type)
        if total_amt > 0:
            fields["amount"] = round(total_amt, 2)
        fields["row_count"] = len(rows)
        return text, fields

    raise ValueError("Unsupported file format")
