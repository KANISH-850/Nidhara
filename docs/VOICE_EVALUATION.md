# NIDHARA 2.2 — Multilingual Voice Evaluation Report

## 1. Verified Cloud Providers & Models
- **STT:** Sarvam `saarika:v2.5`
- **TTS:** Sarvam `bulbul:v3` (speaker: `priya`)
- **LLM:** Google `gemini-3-flash-preview`

## 2. Measured End-to-End Tamil Benchmark
Input: `"இன்று 5000 ரூபாய்க்கு விற்பனை செய்தேன். சரக்கு வாங்க 1500 ரூபாய் செலவு செய்தேன்."`
- **Sarvam TTS (`bulbul:v3`, `priya`):** `2255.5 ms` (`401,468` base64 bytes)
- **Sarvam STT (`saarika:v2.5`):** `912.0 ms` (`"இன்று ஐயாயிரம் ரூபாய்க்கு விற்பனை செய்தேன், சரக்கு வாங்க ஆயிரத்து ஐநூறு ரூபாய் செலவு செய்தேன்."`)
- **Gemini (`gemini-3-flash-preview`):** `5177.0 ms` (extracted `[('income', 5000.0), ('expense', 1500.0)]`)

## 3. Automated Regression Suite
- `5 passed` in `backend/tests/test_nidhara.py` covering health, deterministic fallback, EvidenceGraph ₹7,000 fixture, Voice 2.0 session/turn/confirmation, and Indian number expressions + amount corrections.
