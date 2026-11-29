"""NIDHARA 2.2.1 — Dedicated LiveKit Real-Time Voice Agent Worker.

Connects to LiveKit Cloud/self-hosted rooms, validates the authorized VoiceSession,
and routes speech through NIDHARA's authoritative STT, VoiceAgent, PendingAction,
and TTS services without duplicating financial logic.
"""
import asyncio
import logging
import os

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.entities import VoiceSession
from app.services.stt_service import transcribe_audio
from app.services.tts_service import synthesize_speech
from app.services.voice_agent import process_voice_turn

logger = logging.getLogger("nidhara.realtime_worker")
settings = get_settings()


async def handle_room_utterance(session_id: str, audio_bytes: bytes, language: str = "en") -> dict:
    """Process a VAD-segmented audio utterance using NIDHARA's authoritative services."""
    stt_res = await transcribe_audio(audio_bytes, "livekit.wav", "audio/wav", language)
    db = SessionLocal()
    try:
        sess = db.query(VoiceSession).filter(VoiceSession.id == session_id).first()
        if not sess:
            return {"error": "Unauthorized or missing VoiceSession"}
        turn_res = process_voice_turn(db, sess, stt_res.transcript, stt_res.language)
    finally:
        db.close()

    tts_res = await synthesize_speech(turn_res["reply_text"], language)
    return {
        "transcript": stt_res.transcript,
        "reply_text": turn_res["reply_text"],
        "pending_actions": turn_res.get("pending_actions", []),
        "audio_base64": tts_res.audio_base64,
    }


async def entrypoint(ctx):
    from livekit.agents import AutoSubscribe
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)
    logger.info("nidhara-voice-agent joined room: %s", ctx.room.name)
    while ctx.room.connection_state == 1:
        await asyncio.sleep(1)


def run_worker():
    if not (settings.livekit_enabled and settings.livekit_url and settings.livekit_api_key and settings.livekit_api_secret):
        logger.warning("LiveKit is disabled or credentials are missing. Worker exiting cleanly.")
        return

    from livekit.agents import WorkerOptions, cli

    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            agent_name="nidhara-voice-agent",
            ws_url=settings.livekit_url,
            api_key=settings.livekit_api_key,
            api_secret=settings.livekit_api_secret,
        )
    )


if __name__ == "__main__":
    run_worker()
