import httpx
from pydantic import BaseModel

from app.core.config import get_settings

settings = get_settings()


class TTSResult(BaseModel):
    provider: str  # sarvam, browser, none
    audio_base64: str | None = None
    mime_type: str | None = None
    text: str
    language: str


def get_tts_capabilities() -> dict:
    return {
        "configured_provider": settings.tts_provider,
        "sarvam_available": bool(settings.sarvam_api_key),
        "browser_fallback": True,
    }


async def synthesize_speech(text: str, language: str = "en") -> TTSResult:
    cleaned = text.strip()
    if not cleaned:
        return TTSResult(provider="none", text="", language=language)

    pref = settings.tts_provider.lower()
    use_sarvam = (pref == "sarvam") or (pref == "auto" and bool(settings.sarvam_api_key))

    if use_sarvam and settings.sarvam_api_key:
        lang_code = {"en": "en-IN", "ta": "ta-IN", "hi": "hi-IN"}.get(language, "en-IN")
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    "https://api.sarvam.ai/text-to-speech",
                    headers={"api-subscription-key": settings.sarvam_api_key},
                    json={
                        "text": cleaned[:500],
                        "target_language_code": lang_code,
                        "model": "bulbul:v3",
                        "speaker": "priya",
                    },
                )
                if resp.status_code == 200:
                    audios = resp.json().get("audios", [])
                    if audios:
                        return TTSResult(
                            provider="sarvam",
                            audio_base64=audios[0],
                            mime_type="audio/wav",
                            text=cleaned,
                            language=language,
                        )
        except Exception:
            pass

    if pref == "none":
        return TTSResult(provider="none", text=cleaned, language=language)

    return TTSResult(provider="browser", text=cleaned, language=language)
