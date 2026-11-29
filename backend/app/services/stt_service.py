import os
import tempfile
import httpx
from pydantic import BaseModel

from app.core.config import get_settings

settings = get_settings()
_whisper_model_instance = None

ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/wav",
    "audio/mpeg",
    "audio/mp4",
    "audio/x-wav",
    "video/webm",
}


class STTResult(BaseModel):
    transcript: str
    language: str
    provider: str


def get_stt_capabilities() -> dict:
    faster_whisper_installed = False
    try:
        import faster_whisper  # noqa: F401
        faster_whisper_installed = True
    except ImportError:
        pass

    return {
        "configured_provider": settings.stt_provider,
        "sarvam_available": bool(settings.sarvam_api_key),
        "huggingface_available": bool(settings.hf_token),
        "faster_whisper_available": faster_whisper_installed,
    }


def _resolve_provider() -> str:
    pref = settings.stt_provider.lower()
    if pref != "auto":
        return pref
    if settings.sarvam_api_key:
        return "sarvam"
    if settings.hf_token:
        return "huggingface"
    try:
        import faster_whisper  # noqa: F401
        return "faster_whisper"
    except ImportError:
        return "none"


async def transcribe_audio(audio_bytes: bytes, filename: str, content_type: str, language: str = "auto") -> STTResult:
    if not audio_bytes:
        raise ValueError("Empty audio file")
    if len(audio_bytes) > settings.max_audio_size_bytes:
        raise ValueError("Audio file exceeds 10 MB limit")

    provider = _resolve_provider()
    if provider == "none":
        raise RuntimeError("No server STT provider configured. Use browser speech recognition or text input.")

    if provider == "sarvam":
        if not settings.sarvam_api_key:
            raise RuntimeError("SARVAM_API_KEY is not configured")
        lang_code = {"en": "en-IN", "ta": "ta-IN", "hi": "hi-IN"}.get(language, "unknown")
        async with httpx.AsyncClient(timeout=30.0) as client:
            files = {"file": (filename or "audio.webm", audio_bytes, content_type or "audio/webm")}
            data = {"model": settings.stt_model or "saarika:v2.5", "language_code": lang_code}
            resp = await client.post(
                "https://api.sarvam.ai/speech-to-text",
                headers={"api-subscription-key": settings.sarvam_api_key},
                files=files,
                data=data,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"Sarvam STT failed ({resp.status_code})")
            payload = resp.json()
            return STTResult(
                transcript=payload.get("transcript", "").strip(),
                language=payload.get("language_code", language),
                provider="sarvam",
            )

    if provider == "huggingface":
        if not settings.hf_token:
            raise RuntimeError("HF_TOKEN is not configured")
        model_id = settings.stt_model or "openai/whisper-large-v3-turbo"
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                f"https://api-inference.huggingface.co/models/{model_id}",
                headers={"Authorization": f"Bearer {settings.hf_token}"},
                content=audio_bytes,
            )
            if resp.status_code != 200:
                raise RuntimeError(f"HuggingFace STT failed ({resp.status_code})")
            payload = resp.json()
            text = payload.get("text", "") if isinstance(payload, dict) else ""
            return STTResult(transcript=text.strip(), language=language, provider="huggingface")

    if provider == "faster_whisper":
        global _whisper_model_instance
        from faster_whisper import WhisperModel

        if _whisper_model_instance is None:
            _whisper_model_instance = WhisperModel(
                settings.whisper_model,
                device=settings.whisper_device,
                compute_type=settings.whisper_compute_type,
            )
        suffix = os.path.splitext(filename or "audio.webm")[1] or ".webm"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
            tmp.write(audio_bytes)
            tmp.flush()
            lang_arg = None if language in ("auto", "") else language
            segments, info = _whisper_model_instance.transcribe(tmp.name, language=lang_arg, vad_filter=True)
            text = " ".join(seg.text.strip() for seg in segments).strip()
            return STTResult(transcript=text, language=info.language or language, provider="faster_whisper")

    raise RuntimeError(f"Unsupported STT provider: {provider}")
