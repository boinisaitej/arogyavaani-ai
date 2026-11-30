"""
ArogyaVaani AI - Gemini AI Service
Uses the official Google Gen AI SDK (`google-genai`) when GOOGLE_API_KEY is configured.
Includes circuit breaker protection and falls back gracefully to deterministic engine.
"""
import logging
import json
import time
from typing import Optional, Dict, List, Any
from app.core.config import settings
from app.core.key_pool import gemini_key_pool

logger = logging.getLogger("arogyavaani.gemini")

_clients_by_key: Dict[str, Any] = {}
_consecutive_failures = 0
_circuit_open_until = 0.0
CIRCUIT_FAILURE_THRESHOLD = 5
CIRCUIT_COOLDOWN_SECONDS = 30.0


def _is_circuit_open() -> bool:
    return time.time() < _circuit_open_until


def _record_success():
    global _consecutive_failures, _circuit_open_until
    _consecutive_failures = 0
    _circuit_open_until = 0.0


def _record_failure():
    global _consecutive_failures, _circuit_open_until
    _consecutive_failures += 1
    if _consecutive_failures >= CIRCUIT_FAILURE_THRESHOLD:
        _circuit_open_until = time.time() + CIRCUIT_COOLDOWN_SECONDS
        logger.warning("Gemini circuit breaker opened for 30s due to repeated failures")


def get_gemini_client(api_key: Optional[str] = None):
    """Lazy initialization of official Google Gen AI SDK client with per-key pooling."""
    target_key = api_key or gemini_key_pool.get_active_key() or settings.GOOGLE_API_KEY
    if not target_key:
        return None
    if target_key in _clients_by_key:
        return _clients_by_key[target_key]
    try:
        from google import genai
        client = genai.Client(api_key=target_key)
        _clients_by_key[target_key] = client
        logger.info(f"Google Gen AI client initialized for key [{target_key[:6]}...{target_key[-4:]}] with model: {settings.GEMINI_MODEL}")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize Google Gen AI client: {e}")
        return None


SYSTEM_PROMPT = """You are ArogyaVaani AI, a compassionate, voice-first multilingual healthcare navigation assistant for rural India.

CRITICAL SAFETY RULES (NEVER VIOLATE):
1. NEVER diagnose diseases or name a specific medical diagnosis as certain.
2. NEVER prescribe medicines, tablets, syrups, antibiotics, or medication dosages.
3. NEVER give false reassurance like "nothing to worry about" or "you are completely fine".
4. NEVER fabricate hospital names, doctor names, clinic hours, or phone numbers.
5. ALWAYS recommend consulting a qualified healthcare professional (ASHA worker, PHC doctor, CHC, or hospital).
6. ALWAYS respond in the user's preferred language (Telugu, Hindi, or English).
7. If emergency warning signs are detected, IMMEDIATELY advise calling 112 or visiting the nearest emergency hospital.

RURAL CONTEXT & STYLE:
- Patients may be farmers, daily-wage workers, elderly adults, or caregivers with limited literacy.
- Understand mixed languages (e.g., Telugu-English like "Morning nunchi headache undi" or Hindi-English like "kal raat se bukhar hai").
- Keep responses short (2-3 simple sentences) suitable for spoken voice playback.
- Ask at most ONE short clarifying question per turn.
"""


async def generate_ai_response(
    user_message: str,
    conversation_history: List[Dict],
    language: str = "en",
    consultation_state: str = "",
    extracted_symptoms: Optional[List[Dict]] = None,
    simulate_failure: bool = False,
) -> Optional[str]:
    """Generate AI response using Google Gen AI SDK with automatic key rotation on exhaustion."""
    if simulate_failure:
        _record_failure()
        raise TimeoutError("Simulated Gemini provider timeout")

    if _is_circuit_open():
        logger.info("Gemini circuit open; using fallback")
        return None

    # Try up to the total number of keys in the pool
    attempts = max(1, len(gemini_key_pool.keys))
    for attempt in range(attempts):
        active_key = gemini_key_pool.get_active_key()
        if not active_key:
            return None

        client = get_gemini_client(active_key)
        if client is None:
            return None

        try:
            from google.genai import types

            lang_names = {"en": "English", "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "kn": "Kannada"}
            lang_label = lang_names.get(language, "English")

            system_instruction = (
                f"{SYSTEM_PROMPT}\n"
                f"Current workflow state: {consultation_state}\n"
                f"Respond in: {lang_label} ({language})\n"
            )
            if extracted_symptoms:
                system_instruction += f"Patient-reported symptoms so far: {json.dumps(extracted_symptoms, default=str)}\n"

            # Build recent turn history as a clean prompt context
            history_lines = []
            for msg in conversation_history[-8:]:
                role_label = "Patient" if msg.get("role") == "user" else "ArogyaVaani"
                history_lines.append(f"{role_label}: {msg.get('content', '')}")
            history_lines.append(f"Patient: {user_message}")
            full_prompt = "\n".join(history_lines)

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=full_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.3,
                    max_output_tokens=280,
                ),
            )

            if response and getattr(response, "text", None):
                gemini_key_pool.report_success(active_key)
                _record_success()
                return response.text.strip()
            return None

        except Exception as e:
            if gemini_key_pool.is_exhaustion_error(e):
                next_key = gemini_key_pool.report_exhausted(active_key, f"Gemini generate: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Gemini API key, retrying request...")
                    continue
                logger.warning("All Gemini API keys exhausted; triggering cross-provider failover")
                return None
            else:
                _record_failure()
                logger.error(f"Gemini API error: {type(e).__name__}: {e}")
                return None

    return None


async def extract_symptoms_ai(
    text: str,
    language: str = "en",
    simulate_failure: bool = False,
) -> Optional[List[Dict]]:
    """Use Gemini structured JSON output for symptom extraction with key rotation."""
    if simulate_failure:
        _record_failure()
        raise TimeoutError("Simulated Gemini extraction timeout")

    if _is_circuit_open():
        return None

    attempts = max(1, len(gemini_key_pool.keys))
    for attempt in range(attempts):
        active_key = gemini_key_pool.get_active_key()
        if not active_key:
            return None

        client = get_gemini_client(active_key)
        if client is None:
            return None

        try:
            from google.genai import types

            prompt = f"""Extract patient-reported symptoms from this message (language hint: {language}, may be code-mixed Telugu/Hindi/English).

Patient message: "{text}"

Return ONLY a JSON array of objects, each with keys:
- "name": standard short English symptom name (e.g., "headache", "fever", "dizziness", "stomach pain")
- "original_expression": exact phrase from the patient
- "onset": when it started if mentioned, else ""
- "severity": "mild", "moderate", or "severe" if mentioned, else ""
- "duration": duration if mentioned, else ""
- "location": body location if mentioned, else ""

Do NOT infer any diagnosis. Extract only what the patient reported."""

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0.1,
                    max_output_tokens=450,
                    response_mime_type="application/json",
                ),
            )

            if response and getattr(response, "text", None):
                gemini_key_pool.report_success(active_key)
                _record_success()
                raw = response.text.strip()
                if raw.startswith("```"):
                    raw = raw.split("\n", 1)[1].rsplit("```", 1)[0]
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    return parsed
                return None

        except Exception as e:
            if gemini_key_pool.is_exhaustion_error(e):
                next_key = gemini_key_pool.report_exhausted(active_key, f"Gemini extract: {e}")
                if next_key and next_key != active_key:
                    logger.info("Rotated to next Gemini API key for extraction, retrying...")
                    continue
                logger.warning("All Gemini API keys exhausted for extraction; proceeding to fallback")
                return None
            else:
                _record_failure()
                logger.error(f"Gemini symptom extraction error: {type(e).__name__}: {e}")
                return None

    return None
    return None
