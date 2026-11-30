"""
ArogyaVaani AI - Sarvam AI Voice Service
Integrates Sarvam AI REST APIs for Indian language STT (Saaras) and TTS (Bulbul).
Falls back cleanly to browser Web Speech capabilities when SARVAM_API_KEY is not set.
"""
import logging
import json
import base64
from typing import Optional, Dict, Any, List
import httpx
from app.core.config import settings
from app.core.key_pool import sarvam_key_pool

logger = logging.getLogger("arogyavaani.sarvam")

SARVAM_LANGUAGE_MAP = {
    "en": "en-IN",
    "hi": "hi-IN",
    "te": "te-IN",
    "ta": "ta-IN",
    "kn": "kn-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "bn": "bn-IN",
    "gu": "gu-IN",
}

SARVAM_SPEAKER_MAP = {
    "en": "ishita_enhi_companion",
    "hi": "kavya_hi_conversational",
    "te": "kavya_hi_conversational",
    "ta": "kavya_hi_conversational",
    "kn": "kavya_hi_conversational",
}


async def speech_to_text(
    audio_data: bytes,
    language: str = "en",
    filename: str = "audio.webm",
    content_type: str = "audio/webm",
) -> Dict[str, Any]:
    """
    Convert speech to text using Sarvam AI Saaras STT (`POST /speech-to-text`, multipart/form-data).
    Uses `codemix` mode to handle natural rural Telugu-English / Hindi-English speech.
    Automatically rotates through Sarvam API keys on 429 quota exhaustion.
    """
    if not settings.has_sarvam:
        return {
            "configured": False,
            "transcript": None,
            "provider": "browser_fallback",
            "message": "SARVAM_API_KEY not set. Use browser speech recognition or text input."
        }

    if not audio_data:
        return {
            "configured": True,
            "transcript": "",
            "provider": "sarvam",
            "message": "Empty audio received."
        }

    sarvam_lang = SARVAM_LANGUAGE_MAP.get(language, "en-IN")
    attempts = max(1, len(sarvam_key_pool.keys))

    for attempt in range(attempts):
        active_key = sarvam_key_pool.get_active_key()
        if not active_key:
            break

        try:
            files = {"file": (filename, audio_data, content_type)}
            data = {
                "model": settings.SARVAM_STT_MODEL,
                "mode": "codemix",
                "language_code": sarvam_lang,
            }
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{settings.SARVAM_API_BASE}/speech-to-text",
                    headers={"api-subscription-key": active_key},
                    files=files,
                    data=data,
                )
                status = getattr(response, "status_code", 200)
                if status in (429, 403):
                    next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam STT HTTP {status}")
                    if next_key and next_key != active_key:
                        logger.info("Rotated to next Sarvam API key for STT, retrying...")
                        continue
                    break

                response.raise_for_status()
                result = response.json()
                transcript = result.get("transcript", "")
                detected_lang = result.get("language_code", sarvam_lang)
                sarvam_key_pool.report_success(active_key)
                logger.info(f"Sarvam STT success ({detected_lang}), chars={len(transcript)}")
                return {
                    "configured": True,
                    "transcript": transcript,
                    "language_code": detected_lang,
                    "provider": "sarvam",
                    "message": "OK"
                }

        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 403):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam STT: {e.response.status_code}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for STT, retrying...")
                    continue
            logger.error(f"Sarvam STT HTTP error: {e.response.status_code}")
            break
        except Exception as e:
            if sarvam_key_pool.is_exhaustion_error(e):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam STT: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for STT, retrying...")
                    continue
            logger.error(f"Sarvam STT error: {type(e).__name__}: {e}")
            break

    return {
        "configured": True,
        "transcript": None,
        "provider": "browser_fallback",
        "message": "Sarvam STT keys exhausted or unavailable; falling back to browser speech recognition."
    }


async def text_to_speech(
    text: str,
    language: str = "en",
    speed: float = 1.0,
) -> Optional[bytes]:
    """Convert text to speech using Sarvam AI Bulbul TTS (`POST /text-to-speech`) with key rotation."""
    if not settings.has_sarvam:
        logger.info("Sarvam AI key not set. Browser speech synthesis fallback active.")
        return None

    sarvam_lang = SARVAM_LANGUAGE_MAP.get(language, "en-IN")
    if "v3" in settings.SARVAM_TTS_MODEL:
        speaker = "shubh"
    else:
        speaker = SARVAM_SPEAKER_MAP.get(language, "ishita_enhi_companion")
    clipped_text = text[:2400]

    payload = {
        "text": clipped_text,
        "language_code": sarvam_lang,
        "model": settings.SARVAM_TTS_MODEL,
        "speaker": speaker,
        "pace": max(0.5, min(2.0, speed)),
        "speech_sample_rate": 24000,
    }

    attempts = max(1, len(sarvam_key_pool.keys))
    for attempt in range(attempts):
        active_key = sarvam_key_pool.get_active_key()
        if not active_key:
            break

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{settings.SARVAM_API_BASE}/text-to-speech",
                    headers={
                        "api-subscription-key": active_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                status = getattr(response, "status_code", 200)
                if status in (429, 403):
                    next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam TTS HTTP {status}")
                    if next_key and next_key != active_key:
                        logger.info("Rotated to next Sarvam API key for TTS, retrying...")
                        continue
                    break

                response.raise_for_status()
                result = response.json()
                audios = result.get("audios", [])
                if audios:
                    audio_bytes = base64.b64decode(audios[0])
                    sarvam_key_pool.report_success(active_key)
                    logger.info(f"Sarvam TTS generated for {sarvam_lang}: {len(audio_bytes)} bytes")
                    return audio_bytes

        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 403):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam TTS: {e.response.status_code}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for TTS, retrying...")
                    continue
            logger.error(f"Sarvam TTS HTTP error: {e.response.status_code}")
            break
        except Exception as e:
            if sarvam_key_pool.is_exhaustion_error(e):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam TTS: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for TTS, retrying...")
                    continue
            logger.error(f"Sarvam TTS error: {type(e).__name__}: {e}")
            break

    logger.info("Sarvam TTS unavailable or exhausted; falling back to client browser speech synthesis")
    return None


async def translate_text(text: str, source_lang: str, target_lang: str) -> Optional[str]:
    """Translate text using Sarvam AI when configured."""
    if not settings.has_sarvam:
        return None

    try:
        source_code = SARVAM_LANGUAGE_MAP.get(source_lang, "en-IN")
        target_code = SARVAM_LANGUAGE_MAP.get(target_lang, "en-IN")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.SARVAM_API_BASE}/translate",
                headers={
                    "api-subscription-key": settings.SARVAM_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "input": text,
                    "source_language_code": source_code,
                    "target_language_code": target_code,
                    "speaker_gender": "Female",
                    "mode": "formal",
                    "model": "mayura:v1",
                    "enable_preprocessing": True,
                },
            )
            response.raise_for_status()
            result = response.json()
            return result.get("translated_text", text)

    except Exception as e:
        logger.error(f"Sarvam translate error: {e}")
        return None


SARVAM_LLM_SYSTEM_PROMPT = """You are ArogyaVaani AI, a warm, voice-first multilingual healthcare navigation assistant for rural India.

CRITICAL SAFETY RULES:
1. NEVER diagnose a disease as certain or claim to be a doctor.
2. NEVER prescribe medicines, tablets, syrups, antibiotics, or medication dosages.
3. NEVER give false reassurance (e.g., "nothing to worry about", "you are completely fine").
4. NEVER invent hospital names, doctor names, opening hours, or phone numbers (except official India 112 / 108 emergency helplines).
5. ALWAYS respond directly to what the patient actually said, using simple everyday words suitable for spoken voice playback (2 to 4 short sentences).
6. ALWAYS respond in the patient's preferred language (English, Hindi Devanagari, or Telugu script).
7. Ask at most ONE gentle clarifying question per turn when helpful, and recommend consulting a qualified healthcare professional (ASHA worker, PHC, CHC, or hospital).
"""


async def generate_sarvam_chat_response(
    user_message: str,
    conversation_history: List[Dict],
    language: str = "en",
    consultation_state: str = "",
    extracted_symptoms: Optional[List[Dict]] = None,
    rag_context: Optional[List[Dict]] = None,
    simulate_failure: bool = False,
) -> Optional[str]:
    """Generate conversational response using Sarvam AI Chat Completions (`sarvam-105b-conversations`)."""
    if simulate_failure:
        raise TimeoutError("Simulated Sarvam LLM timeout")

    if not settings.has_sarvam:
        return None

    lang_labels = {"en": "English", "hi": "Hindi (हिन्दी Devanagari)", "te": "Telugu (తెలుగు script)"}
    lang_label = lang_labels.get(language, "English")

    context_parts = [
        SARVAM_LLM_SYSTEM_PROMPT,
        f"Preferred response language: {lang_label} ({language})",
        f"Workflow state: {consultation_state}",
    ]
    if extracted_symptoms:
        context_parts.append(f"Extracted symptoms so far: {json.dumps(extracted_symptoms, ensure_ascii=False)}")
    if rag_context:
        context_parts.append(f"Curated WHO/NHM guidance snippets: {json.dumps(rag_context[:2], ensure_ascii=False)}")

    messages = [{"role": "system", "content": "\n".join(context_parts)}]
    for msg in conversation_history[-6:]:
        role = "assistant" if msg.get("role") == "assistant" else "user"
        text = str(msg.get("content", "")).strip()
        if not text:
            continue
        if messages[-1]["role"] == role:
            messages[-1]["content"] += "\n" + text
        else:
            messages.append({"role": role, "content": text})

    latest_prompt = user_message.strip()
    if messages[-1]["role"] == "user":
        messages[-1]["content"] += "\n" + latest_prompt
    else:
        messages.append({"role": "user", "content": latest_prompt})

    payload = {
        "model": settings.SARVAM_CHAT_MODEL,
        "messages": messages,
        "temperature": 0.4,
        "max_tokens": 280,
    }

    attempts = max(1, len(sarvam_key_pool.keys))
    for attempt in range(attempts):
        active_key = sarvam_key_pool.get_active_key()
        if not active_key:
            break

        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                response = await client.post(
                    f"{settings.SARVAM_API_BASE}/v2/chat/completions",
                    headers={
                        "api-subscription-key": active_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                status = getattr(response, "status_code", 200)
                if status in (429, 403):
                    next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam chat HTTP {status}")
                    if next_key and next_key != active_key:
                        logger.info("Rotated to next Sarvam API key for Chat, retrying...")
                        continue
                    break

                response.raise_for_status()
                data = response.json()
                choices = data.get("choices", [])
                if choices:
                    content = (choices[0].get("message", {}).get("content") or "").strip()
                    if content:
                        sarvam_key_pool.report_success(active_key)
                        logger.info("Sarvam chat response generated (%s)", settings.SARVAM_CHAT_MODEL)
                        return content

        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 403):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam chat: {e.response.status_code}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for Chat, retrying...")
                    continue
            logger.warning(f"Sarvam chat HTTP error: {e.response.status_code}")
            break
        except Exception as e:
            if sarvam_key_pool.is_exhaustion_error(e):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam chat: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for Chat, retrying...")
                    continue
            logger.warning(f"Sarvam chat error: {type(e).__name__}: {e}")
            break

    return None


async def extract_symptoms_sarvam(
    text: str,
    language: str = "en",
    simulate_failure: bool = False,
) -> Optional[List[Dict]]:
    """Extract structured patient-reported symptoms using Sarvam AI Chat Completions with key rotation."""
    if simulate_failure:
        raise TimeoutError("Simulated Sarvam extraction timeout")

    if not settings.has_sarvam:
        return None

    prompt = (
        f"Extract patient-reported symptoms from this message (language hint: {language}, may be code-mixed).\n"
        f'Patient message: "{text}"\n\n'
        "Return ONLY a JSON array of objects with keys: "
        '"name", "original_expression", "onset", "severity", "duration", "location". '
        "Do NOT infer diagnoses; return [] if no symptoms are stated."
    )

    attempts = max(1, len(sarvam_key_pool.keys))
    for attempt in range(attempts):
        active_key = sarvam_key_pool.get_active_key()
        if not active_key:
            break

        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                response = await client.post(
                    f"{settings.SARVAM_API_BASE}/v2/chat/completions",
                    headers={
                        "api-subscription-key": active_key,
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.SARVAM_CHAT_MODEL,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.1,
                        "max_tokens": 400,
                    },
                )
                status = getattr(response, "status_code", 200)
                if status in (429, 403):
                    next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam extract HTTP {status}")
                    if next_key and next_key != active_key:
                        logger.info("Rotated to next Sarvam API key for extraction, retrying...")
                        continue
                    break

                response.raise_for_status()
                data = response.json()
                raw = (data.get("choices", [{}])[0].get("message", {}).get("content") or "").strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    sarvam_key_pool.report_success(active_key)
                    return parsed

        except httpx.HTTPStatusError as e:
            if e.response.status_code in (429, 403):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam extract: {e.response.status_code}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for extraction, retrying...")
                    continue
            logger.warning(f"Sarvam extraction HTTP error: {e.response.status_code}")
            break
        except Exception as e:
            if sarvam_key_pool.is_exhaustion_error(e):
                next_key = sarvam_key_pool.report_exhausted(active_key, f"Sarvam extract: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Sarvam API key for extraction, retrying...")
                    continue
            logger.warning(f"Sarvam symptom extraction error: {type(e).__name__}: {e}")
            break

    return None


def get_voice_status() -> dict:
    """Get voice service status."""
    return {
        "sarvam_configured": settings.has_sarvam,
        "stt_model": settings.SARVAM_STT_MODEL if settings.has_sarvam else "browser_fallback",
        "tts_model": settings.SARVAM_TTS_MODEL if settings.has_sarvam else "browser_fallback",
        "chat_model": settings.SARVAM_CHAT_MODEL if settings.has_sarvam else "deterministic",
        "supported_languages": list(SARVAM_LANGUAGE_MAP.keys()),
        "message": (
            "Sarvam AI voice & LLM services active"
            if settings.has_sarvam
            else "SARVAM_API_KEY not set — using browser Web Speech fallback"
        ),
    }
