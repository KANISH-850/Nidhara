import json
import re
from datetime import date
from pydantic import BaseModel, Field

from app.core.config import get_settings

settings = get_settings()

TAMIL_NUMBER_WORDS = {
    "நூறு": 100,
    "இருநூறு": 200,
    "ஐந்நூறு": 500,
    "ஆயிரம்": 1000,
    "இரண்டாயிரம்": 2000,
    "மூவாயிரம்": 3000,
    "ஐந்தாயிரம்": 5000,
    "ஐயாயிரம்": 5000,
    "பத்தாயிரம்": 10000,
    "ஒரு லட்சம்": 100000,
}

HINDI_NUMBER_WORDS = {
    "सौ": 100,
    "पांच सौ": 500,
    "हजार": 1000,
    "दो हजार": 2000,
    "पाँच हजार": 5000,
    "पांच हजार": 5000,
    "डेढ़ लाख": 150000,
    "एक लाख": 100000,
}

ENGLISH_NUMBER_WORDS = {
    "one lakh twenty thousand": 120000,
    "half a lakh": 50000,
    "one lakh": 100000,
    "five thousand": 5000,
}


class ProposedTransaction(BaseModel):
    tx_type: str = Field(pattern="^(income|expense|special)$")
    category: str
    amount: float = Field(gt=0)
    payment_method: str = "cash"
    description: str
    tx_date: str = Field(default_factory=lambda: date.today().isoformat())


class VoiceParseResult(BaseModel):
    intent: str  # record_transaction, query_summary, query_schemes, general_help
    provider: str  # gemini, deterministic_fallback
    reply_text: str
    proposals: list[ProposedTransaction] = Field(default_factory=list)
    requires_confirmation: bool = False


def _extract_amounts_and_clauses(text: str) -> list[ProposedTransaction]:
    # Split on "and", "மற்றும்", "और", or comma followed by space (not commas inside numbers like 5,000)
    clauses = re.split(r"\b(?:and|மற்றும்|और)\b|,\s+", text, flags=re.IGNORECASE)
    proposals: list[ProposedTransaction] = []

    for clause in clauses:
        c = clause.strip()
        if not c:
            continue

        # Find numeric amount
        num_match = re.search(r"(?:₹|rs\.?|inr|ரூபாய்|रुपये)?\s*(\d[\d,]*(?:\.\d{1,2})?)", c, re.IGNORECASE)
        amount = None
        if num_match:
            raw_num = num_match.group(1).replace(",", "")
            try:
                amount = float(raw_num)
            except ValueError:
                amount = None

        if amount is None:
            for word, val in {**ENGLISH_NUMBER_WORDS, **TAMIL_NUMBER_WORDS, **HINDI_NUMBER_WORDS}.items():
                if word in c.lower():
                    amount = float(val)
                    break

        if not amount or amount <= 0:
            continue

        lower = c.lower()
        is_expense = any(
            kw in lower
            for kw in [
                "spent", "spend", "expense", "bought", "purchase", "paid", "rent", "electricity", "stock",
                "செலவு", "வாங்கினேன்", "வாடகை",
                "खर्च", "खरीदा", "किराया",
            ]
        )
        tx_type = "expense" if is_expense else "income"

        if is_expense:
            if "rent" in lower or "வாடகை" in lower or "किराया" in lower:
                category = "Rent"
            elif "electric" in lower or "மின்" in lower or "बिजली" in lower:
                category = "Electricity"
            elif "stock" in lower or "inventory" in lower or "சரக்கு" in lower:
                category = "Inventory"
            else:
                category = "Other expenses"
        else:
            category = "Product sales"

        payment_method = "upi" if ("upi" in lower or "gpay" in lower or "phonepe" in lower) else "cash"

        proposals.append(
            ProposedTransaction(
                tx_type=tx_type,
                category=category,
                amount=amount,
                payment_method=payment_method,
                description=c[:200],
                tx_date=date.today().isoformat(),
            )
        )

    return proposals


def parse_voice_utterance(text: str, language: str = "en", allow_external_ai: bool = False) -> VoiceParseResult:
    cleaned = text.strip()
    if not cleaned:
        return VoiceParseResult(
            intent="general_help",
            provider="deterministic_fallback",
            reply_text="Please speak or type your business transaction or question.",
            proposals=[],
            requires_confirmation=False,
        )

    # Try Gemini if configured and consented
    if allow_external_ai and settings.gemini_api_key:
        try:
            from google import genai

            client = genai.Client(api_key=settings.gemini_api_key)
            prompt = (
                f"You are NIDHARA's Intake Agent for an Indian MSME. Language: {language}. "
                f"Extract any financial transactions from this user utterance: '{cleaned}'. "
                "Respond ONLY with valid JSON matching: "
                '{"intent": "record_transaction|query_summary|query_schemes|general_help", '
                '"reply_text": "short helpful response in user language", '
                '"proposals": [{"tx_type": "income|expense", "category": "Product sales|Inventory|Rent|Other expenses", '
                '"amount": 1000, "payment_method": "cash|upi|bank", "description": "..."}]}'
            )
            resp = client.models.generate_content(model=settings.gemini_model, contents=prompt)
            raw = resp.text.strip()
            if raw.startswith("```"):
                raw = re.sub(r"^```(?:json)?|```$", "", raw, flags=re.MULTILINE).strip()
            data = json.loads(raw)
            proposals = [ProposedTransaction(**p) for p in data.get("proposals", [])]
            return VoiceParseResult(
                intent=data.get("intent", "record_transaction" if proposals else "general_help"),
                provider="gemini",
                reply_text=data.get("reply_text", "I have prepared your transaction for review."),
                proposals=proposals,
                requires_confirmation=len(proposals) > 0,
            )
        except Exception:
            # Fall back to deterministic parser
            pass

    # Deterministic local fallback
    lower = cleaned.lower()
    if any(k in lower for k in ["scheme", "loan", "mudra", "pmegp", "திட்டம்", "கடன்", "योजना", "ऋण"]):
        return VoiceParseResult(
            intent="query_schemes",
            provider="deterministic_fallback",
            reply_text="You can view matching government schemes like PM MUDRA and PMEGP in the Schemes tab.",
            proposals=[],
            requires_confirmation=False,
        )

    proposals = _extract_amounts_and_clauses(cleaned)
    if proposals:
        msg = (
            f"Found {len(proposals)} transaction(s). Please review and confirm to save."
            if language == "en"
            else f"{len(proposals)} பரிவர்த்தனை(கள்) கண்டறியப்பட்டன. சேமிக்க உறுதிப்படுத்தவும்."
            if language == "ta"
            else f"{len(proposals)} लेनदेन मिले। सहेजने के लिए कृपया पुष्टि करें।"
        )
        return VoiceParseResult(
            intent="record_transaction",
            provider="deterministic_fallback",
            reply_text=msg,
            proposals=proposals,
            requires_confirmation=True,
        )

    return VoiceParseResult(
        intent="general_help",
        provider="deterministic_fallback",
        reply_text="I could not detect an amount. Try saying: 'Sold goods for 2000 rupees' or 'Spent 500 on stock'.",
        proposals=[],
        requires_confirmation=False,
    )
