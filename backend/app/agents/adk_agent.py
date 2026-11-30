"""
ArogyaVaani AI - Google ADK (Agent Development Kit) Conversational Agent
Uses open-source `google-adk` with Gemini Flash and function tools
to answer rural patient queries naturally in English, Hindi, or Telugu.
"""
import os
import json
import logging
from typing import List, Dict, Optional

from app.core.config import settings
from app.core.key_pool import gemini_key_pool
from app.database.session import SessionLocal, ensure_db_initialized
from app.rag.knowledge_service import knowledge_service
from app.services.consultation_engine import consultation_engine

logger = logging.getLogger("arogyavaani.adk")

try:
    from google.adk.agents import LlmAgent
    from google.adk.runners import InMemoryRunner
    from google.adk.tools import FunctionTool
    from google.genai import types as genai_types
    HAS_ADK = True
except ImportError:  # pragma: no cover
    HAS_ADK = False


def tool_search_health_guidance(query: str, language: str = "en") -> str:
    """Run Agentic RAG across curated WHO, MoHFW India, and NHM guidance for a symptom or rural health question."""
    ensure_db_initialized()
    db = SessionLocal()
    try:
        res = knowledge_service.agentic_retrieve(query, symptoms=[], language=language, db=db, limit=3)
        return json.dumps(res, ensure_ascii=False)
    finally:
        db.close()


def tool_get_care_navigation(symptoms_csv: str, severity: str = "moderate", language: str = "en") -> str:
    """Determine recommended care level (ASHA Worker, PHC, CHC, or Emergency) for reported symptoms."""
    symptoms = [{"name": s.strip(), "severity": severity} for s in symptoms_csv.split(",") if s.strip()]
    care_level, urgency, reason = consultation_engine.determine_care_level(symptoms, False)
    details = consultation_engine.get_navigation_details(care_level, language)
    return json.dumps(
        {"care_level": care_level, "urgency": urgency, "reason": reason, "details": details},
        ensure_ascii=False,
    )


ADK_SYSTEM_INSTRUCTION = """You are ArogyaVaani AI, a warm, voice-first multilingual healthcare navigation assistant for rural India.

CRITICAL SAFETY RULES:
1. NEVER diagnose a disease as certain or claim to be a doctor.
2. NEVER prescribe medicines, tablets, antibiotics, or medication dosages.
3. NEVER give false reassurance (e.g., "nothing to worry about").
4. NEVER invent hospital names, doctor names, opening hours, or phone numbers (except official India 112 / 108 emergency helplines).
5. ALWAYS respond directly to what the patient actually asked, using simple everyday words suitable for spoken voice playback (2 to 4 short sentences).
6. Respond strictly in the patient's language (`en` = English, `hi` = Hindi Devanagari, `te` = Telugu script).
7. Use your tools (`tool_search_health_guidance` and `tool_get_care_navigation`) when relevant to ground precautionary tips and care routing (ASHA worker, PHC, CHC, or hospital).
8. End with one gentle clarifying question if symptom onset or severity is still unknown, or advise consulting a qualified healthcare worker.
"""


_adk_runner = None


def _get_adk_runner():
    global _adk_runner
    if not HAS_ADK or not settings.has_gemini:
        return None
    active_key = gemini_key_pool.get_active_key() or settings.GOOGLE_API_KEY
    if active_key:
        os.environ["GOOGLE_API_KEY"] = active_key
    if _adk_runner is None:
        agent = LlmAgent(
            name="arogyavaani_voice_navigator",
            model=settings.GEMINI_MODEL,
            instruction=ADK_SYSTEM_INSTRUCTION,
            tools=[
                FunctionTool(tool_search_health_guidance),
                FunctionTool(tool_get_care_navigation),
            ],
        )
        _adk_runner = InMemoryRunner(agent=agent, app_name="arogyavaani_app")
    return _adk_runner


async def run_adk_voice_agent(
    user_message: str,
    language: str,
    consultation_state: str,
    history: List[Dict],
    symptoms: List[Dict],
    rag_context: List[Dict],
    simulate_failure: bool = False,
) -> Optional[str]:
    """Execute Google ADK LlmAgent to generate a tailored, spoken-friendly response."""
    if simulate_failure:
        raise TimeoutError("Simulated ADK/Gemini provider timeout")

    runner = _get_adk_runner()
    if runner is None:
        return None

    try:
        lang_labels = {"en": "English", "hi": "Hindi (हिन्दी)", "te": "Telugu (తెలుగు)"}
        recent_turns = "\n".join(
            f"{'Patient' if m.get('role') == 'user' else 'Assistant'}: {m.get('content', '')}"
            for m in history[-6:]
        )
        context_prompt = (
            f"Preferred response language: {lang_labels.get(language, 'English')} ({language})\n"
            f"Workflow state: {consultation_state}\n"
            f"Extracted symptoms so far: {json.dumps(symptoms, ensure_ascii=False)}\n"
            f"Curated WHO/NHM guidance snippets: {json.dumps(rag_context[:2], ensure_ascii=False)}\n"
            f"Recent conversation:\n{recent_turns}\n\n"
            f"Latest patient message: {user_message}\n\n"
            f"Reply directly to the patient's message in {lang_labels.get(language, 'English')}, keeping it concise and natural to speak aloud."
        )

        session = await runner.session_service.create_session(
            app_name="arogyavaani_app",
            user_id="patient",
        )
        content = genai_types.Content(
            role="user",
            parts=[genai_types.Part(text=context_prompt)],
        )

        final_text = None
        async for event in runner.run_async(
            user_id="patient",
            session_id=session.id,
            new_message=content,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                parts = [p.text for p in event.content.parts if getattr(p, "text", None)]
                if parts:
                    final_text = " ".join(parts).strip()
        return final_text
    except Exception as exc:
        active_key = gemini_key_pool.get_active_key()
        if active_key and gemini_key_pool.is_exhaustion_error(exc):
            gemini_key_pool.report_exhausted(active_key, f"ADK: {exc}")
            global _adk_runner
            _adk_runner = None
            logger.warning("ADK encountered quota exhaustion; rotated key, resetting runner")
        else:
            logger.warning("ADK runner error (%s); caller may fall back", exc)
        return None
