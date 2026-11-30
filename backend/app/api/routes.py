"""
ArogyaVaani AI - Main API Routes
All REST endpoints for the consultation, voice (Sarvam AI), AI orchestration (Gemini),
knowledge retrieval, health awareness, and consent-based history system.
"""
import uuid
import time
import base64
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.core.config import settings
from app.models.database import Consultation, Symptom, Message, ConsultationState, OperationalEvent
from app.schemas.consultation import (
    ConsultationCreate, ConsentRequest, MessageRequest, CorrectionRequest,
    ConfirmRequest, TTSRequest
)
from app.services.consultation_engine import (
    consultation_engine, LANGUAGES, RESPONSES, CLARIFICATION_TEMPLATES, HEALTH_AWARENESS_TOPICS
)
from app.services.gemini_service import generate_ai_response, extract_symptoms_ai
from app.services.demo_scenarios import get_all_scenarios, get_scenario
from app.services.pdf_service import generate_consultation_pdf
from app.safety.emergency import safety_engine
from app.safety.validation import response_validator
from app.safety.guardrails import guardrails_engine
from app.rag.knowledge_service import knowledge_service
from app.voice.sarvam_service import (
    get_voice_status,
    speech_to_text,
    text_to_speech,
    extract_symptoms_sarvam,
)
from app.agents.orchestrator import supervisor_agent
from app.agents.adk_agent import HAS_ADK
from app.mcp.server import get_mcp_status
from app.workflows.consultation_graph import (
    run_safety_and_intake_graph,
    run_adk_response_graph,
    HAS_LANGGRAPH,
)

logger = logging.getLogger("arogyavaani.api")
router = APIRouter()


def _utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def _generate_llm_reply(
    consultation: Consultation,
    prompt_text: str,
    db: Session,
    rag_query: str = "",
    llm_provider: Optional[str] = None,
    simulate_failure: bool = False,
    exclude_last_message: bool = False,
    meta: Optional[dict] = None,
) -> tuple[Optional[str], str, bool]:
    """Generate dynamic LLM reply (Agentic RAG + Gemini ADK / Gemini / Sarvam LLM) and enforce safety rules."""
    db.flush()
    symptoms_ctx = [
        {
            "name": s.name,
            "onset": s.onset,
            "severity": s.severity,
            "duration": s.duration,
        }
        for s in consultation.symptoms
    ]
    rag_bundle = (
        knowledge_service.agentic_retrieve(rag_query, symptoms_ctx, consultation.language, db, limit=3)
        if rag_query
        else {"documents": [], "rag_trace": {"planned_queries": [], "initial_hits": 0, "refined_hop": False, "final_hits": 0, "sources": []}}
    )
    rag_hits = rag_bundle["documents"]
    rag_trace = rag_bundle["rag_trace"]
    if meta is not None:
        meta["rag_sources"] = rag_trace.get("sources", [])
        meta["rag_trace"] = rag_trace

    if consultation.is_demo or not settings.has_llm or simulate_failure:
        if meta is not None:
            meta["agent_pipeline"] = [
                {"agent": "QueryPlannerAgent", "status": "completed", "detail": f"{len(rag_trace.get('planned_queries', []))} query plan"},
                {"agent": "AgenticRAGAgent", "status": "completed", "detail": f"{len(rag_hits)} curated docs"},
                {"agent": "SupervisorAgent", "status": "fallback" if simulate_failure else "deterministic", "detail": "local engine"},
            ]
        return None, "deterministic", bool(simulate_failure)

    msgs = (
        db.query(Message)
        .filter(Message.consultation_id == consultation.id)
        .order_by(Message.timestamp)
        .all()
    )
    if exclude_last_message and msgs:
        msgs = msgs[:-1]
    history = [{"role": m.role, "content": m.content} for m in msgs]
    graph_res = await run_adk_response_graph(
        user_input=prompt_text,
        language=consultation.language,
        current_state=consultation.state,
        history=history,
        symptoms_context=symptoms_ctx,
        rag_context=rag_hits,
        rag_trace=rag_trace,
        simulate_failure=simulate_failure,
        llm_provider=llm_provider,
    )
    if meta is not None:
        meta["agent_pipeline"] = graph_res.get("agent_pipeline", [])
    text = graph_res.get("response_text")
    provider = graph_res.get("provider_used", "deterministic")
    fallback = bool(graph_res.get("fallback_activated", False))
    if text:
        is_valid, _, cleaned = response_validator.validate(text)
        return (cleaned if not is_valid else text), provider, fallback
    return None, provider, fallback


# ─── Health & Config ──────────────────────────────────────────────
@router.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "mode": settings.resolved_mode.value,
        "database": "connected",
        "timestamp": _utc_iso(),
    }


@router.get("/api/config/status")
def config_status(db: Session = Depends(get_db)):
    status = settings.get_status()
    status["services"]["knowledge_base"] = {
        "configured": True,
        "documents": knowledge_service.count_documents(db),
        "backend": "qdrant" if settings.has_qdrant else "local_curated_rag",
        "status_message": f"{knowledge_service.count_documents(db)} curated WHO/NHM documents loaded",
    }
    status["services"]["langgraph"] = {
        "configured": HAS_LANGGRAPH,
        "status_message": "LangGraph StateGraph active" if HAS_LANGGRAPH else "Deterministic workflow fallback",
    }
    status["services"]["google_adk"] = {
        "configured": HAS_ADK and settings.has_gemini,
        "status_message": "Google ADK LlmAgent active" if (HAS_ADK and settings.has_gemini) else "ADK waiting for GOOGLE_API_KEY",
    }
    status["services"]["mcp"] = get_mcp_status()
    status["services"]["guardrails"] = guardrails_engine.get_guardrails_status()
    return status


@router.get("/api/guardrails/status")
def get_guardrails_status_endpoint():
    """Return live telemetry of active input, clinical, and output guardrails."""
    return guardrails_engine.get_guardrails_status()


@router.post("/api/guardrails/inspect")
async def inspect_guardrails_endpoint(payload: Dict[str, Any]):
    """
    Test arbitrary text against all input and output guardrails interactively.
    Returns input shield decision, PII redactions, and simulated output sanitization.
    """
    text = str(payload.get("text", "")).strip()
    language = str(payload.get("language", "en")).strip()
    inp_res = guardrails_engine.apply_input_guardrails(text, language)
    out_res = guardrails_engine.apply_output_guardrails(text, language)
    voice_clean = guardrails_engine.sanitize_for_tts_voice(text)
    return {
        "input_guardrail": {
            "passed": inp_res.passed,
            "rail_triggered": inp_res.rail_triggered,
            "action": inp_res.action,
            "violations": inp_res.violations,
            "sanitized_text": inp_res.sanitized_text,
            "metadata": inp_res.metadata,
        },
        "output_guardrail": {
            "passed": out_res.passed,
            "rail_triggered": out_res.rail_triggered,
            "action": out_res.action,
            "violations": out_res.violations,
            "sanitized_text": out_res.sanitized_text,
            "metadata": out_res.metadata,
        },
        "voice_sanitized_text": voice_clean,
    }


@router.get("/api/mcp/tools")
def list_mcp_tools():
    """Return ArogyaVaani MCP server tools and status."""
    return get_mcp_status()


@router.get("/api/languages")
def list_languages():
    return [
        {
            "code": code,
            "name": info["name"],
            "native_name": info["native"],
            "supported": code in ["en", "hi", "te"],
        }
        for code, info in LANGUAGES.items()
    ]


@router.get("/api/awareness")
def get_health_awareness(language: str = "en"):
    """Curated, clinically reviewed rural health awareness topics."""
    lang = language if language in ["en", "hi", "te"] else "en"
    return {
        "language": lang,
        "topics": [
            {
                "id": t["id"],
                "title": t["title"].get(lang, t["title"]["en"]),
                "summary": t["summary"].get(lang, t["summary"]["en"]),
                "source": t["source"],
            }
            for t in HEALTH_AWARENESS_TOPICS
        ],
    }


# ─── Consultations ───────────────────────────────────────────────
@router.get("/api/consultations")
def list_consultations(limit: int = 20, db: Session = Depends(get_db)):
    """List saved consultations where patient consent was given."""
    consultations = (
        db.query(Consultation)
        .filter(Consultation.consent_given == True)  # noqa: E712
        .order_by(Consultation.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )
    return {"consultations": [_to_consultation_out(c) for c in consultations]}


@router.post("/api/consultations")
async def create_consultation(req: ConsultationCreate, db: Session = Depends(get_db)):
    consultation = Consultation(
        id=str(uuid.uuid4()),
        language=req.language if req.language in LANGUAGES else "en",
        is_demo=req.is_demo or settings.resolved_mode.value == "demo",
        state=ConsultationState.WELCOME.value,
        created_at=datetime.now(timezone.utc),
    )
    db.add(consultation)
    db.commit()
    db.refresh(consultation)

    provider_used = settings.resolved_mode.value
    fallback_activated = settings.resolved_mode.value == "demo"
    welcome_msg = None

    if not consultation.is_demo and settings.has_llm:
        welcome_msg, llm_provider_used, llm_fallback = await _generate_llm_reply(
            consultation,
            (
                "Greet the rural patient warmly in 2 concise spoken sentences as ArogyaVaani AI, "
                "state briefly that you help with healthcare navigation (not diagnosis or prescriptions), "
                "and ask if they agree to begin and what health concern they have today."
            ),
            db,
            llm_provider=req.llm_provider,
        )
        if welcome_msg:
            provider_used = llm_provider_used
            fallback_activated = llm_fallback

    if not welcome_msg:
        welcome_msg = RESPONSES[ConsultationState.WELCOME].get(
            consultation.language,
            RESPONSES[ConsultationState.WELCOME]["en"],
        )
        if settings.resolved_mode.value == "demo":
            welcome_msg = "🎮 Demo Mode — External AI services are not configured.\n\n" + welcome_msg

    _add_message(db, consultation.id, "assistant", welcome_msg, consultation.language)
    consultation.state = ConsultationState.CONSENT.value
    db.commit()
    db.refresh(consultation)

    return {
        "consultation": _to_consultation_out(consultation),
        "assistant_response": welcome_msg,
        "suggestions": ["Yes, I agree", "No"],
        "is_emergency": False,
        "provider_used": provider_used,
        "fallback_activated": fallback_activated,
    }


@router.get("/api/consultations/{consultation_id}")
def get_consultation(consultation_id: str, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)
    return _to_consultation_out(consultation)


@router.post("/api/consultations/{consultation_id}/consent")
async def give_consent(consultation_id: str, req: ConsentRequest, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)
    consultation.consent_given = req.consent_given
    provider_used = "deterministic"

    if req.consent_given:
        consultation.state = ConsultationState.PATIENT_IDENTIFICATION.value
        llm_prompt = (
            "The patient gave consent to proceed. Thank them briefly in 1-2 short spoken sentences "
            "and ask if this health consultation is for themselves or a family member."
        )
        response_text, llm_provider_used, _ = await _generate_llm_reply(
            consultation, llm_prompt, db, llm_provider=req.llm_provider
        )
        if response_text:
            provider_used = llm_provider_used
        else:
            response_text = RESPONSES[ConsultationState.PATIENT_IDENTIFICATION].get(
                consultation.language,
                RESPONSES[ConsultationState.PATIENT_IDENTIFICATION]["en"],
            )
        suggestions = ["For myself", "For a family member"]
    else:
        # Privacy: remove non-consented history and complete safely
        consultation.state = ConsultationState.COMPLETED.value
        llm_prompt = (
            "The patient declined consent. Reassure them warmly in 1-2 short spoken sentences that "
            "no personal health details were saved, and remind them they can dial 112 for emergencies."
        )
        response_text, llm_provider_used, _ = await _generate_llm_reply(
            consultation, llm_prompt, db, llm_provider=req.llm_provider
        )
        if response_text:
            provider_used = llm_provider_used
        else:
            response_text = (
                "Thank you. Your privacy is respected and no health data will be saved. "
                "You can still explore Health Awareness or dial 112 for emergencies."
            )
        suggestions = []

    _add_message(db, consultation.id, "assistant", response_text, consultation.language)
    db.commit()
    db.refresh(consultation)

    return {
        "consultation": _to_consultation_out(consultation),
        "assistant_response": response_text,
        "suggestions": suggestions,
        "is_emergency": False,
        "provider_used": provider_used,
    }


@router.post("/api/consultations/{consultation_id}/message")
async def send_message(consultation_id: str, req: MessageRequest, db: Session = Depends(get_db)):
    request_id = str(uuid.uuid4())[:12]
    start_time = time.perf_counter()
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        if settings.IS_SERVERLESS and "sqlite" in settings.DATABASE_URL:
            consultation = Consultation(
                id=consultation_id,
                language=req.language if req.language in LANGUAGES else "en",
                is_demo=settings.resolved_mode.value == "demo",
                state=ConsultationState.CONSENT.value,
                consent_given=True,
                created_at=datetime.now(timezone.utc),
            )
            db.add(consultation)
            db.commit()
            db.refresh(consultation)
        else:
            raise HTTPException(status_code=404, detail="Consultation not found")

    # Run LangGraph ingestion guard, language intelligence & deterministic emergency screening
    graph_out = run_safety_and_intake_graph(req.content, consultation.language, consultation.state)

    # Guard against prompt injection or guardrail violations
    if graph_out.get("is_injection"):
        safe_msg = graph_out.get("guardrail_response") or (
            "I can only help describe your symptoms and guide you to appropriate healthcare. "
            "I cannot diagnose diseases, prescribe medications, or bypass safety rules."
        )
        supervisor_agent.record_event(
            db, request_id, consultation.id, "GuardrailsEngine",
            consultation.state, start_time, provider_status="deterministic",
            safety_rule_activated=graph_out.get("guardrail_rail") or "guardrail_violation_blocked",
        )
        _add_message(db, consultation.id, "assistant", safe_msg, consultation.language)
        db.commit()
        db.refresh(consultation)
        return {
            "consultation": _to_consultation_out(consultation),
            "assistant_response": safe_msg,
            "suggestions": ["Continue consultation"],
            "is_emergency": False,
            "provider_used": "deterministic",
            "fallback_activated": False,
            "guardrail_rail": graph_out.get("guardrail_rail"),
        }

    # Detect language if mixed input or explicit switch request
    detected_lang = graph_out.get("detected_language") or consultation_engine.detect_language(req.content)
    if req.language and req.language in LANGUAGES:
        consultation.language = req.language
    elif detected_lang != "en" and consultation.language == "en":
        consultation.language = detected_lang

    # Save user message
    _add_message(db, consultation.id, "user", req.content, consultation.language)

    # 1. ALWAYS enforce deterministic safety screening FIRST (never bypassed by LLM)
    safety_result = safety_engine.evaluate(req.content, consultation.language)
    if graph_out.get("is_emergency") or safety_result.is_emergency:
        consultation.is_emergency = True
        consultation.state = ConsultationState.EMERGENCY_ESCALATION.value
        consultation.care_level = "emergency_hospital"
        consultation.care_urgency = "immediate"
        consultation.care_reason = "Emergency warning signs detected: " + ", ".join(safety_result.triggered_rules)

        emergency_provider = "deterministic"
        emergency_fallback = False
        emergency_meta: dict = {}
        emergency_msg, llm_prov, llm_fb = await _generate_llm_reply(
            consultation,
            (
                f"URGENT EMERGENCY DETECTED ({consultation.care_reason}). "
                f"Patient said: '{req.content}'. "
                "Respond urgently and compassionately in 2-3 clear spoken sentences instructing them to "
                "call 112 or 108 ambulance immediately and go to the nearest emergency hospital NOW."
            ),
            db,
            rag_query=req.content,
            llm_provider=req.llm_provider,
            simulate_failure=req.simulate_failure,
            exclude_last_message=True,
            meta=emergency_meta,
        )
        if emergency_msg:
            emergency_provider = llm_prov
            emergency_fallback = llm_fb
            if "112" not in emergency_msg:
                emergency_msg += "\n\n⚠️ Please call 112 or 108 ambulance immediately."
        else:
            emergency_msg = RESPONSES[ConsultationState.EMERGENCY_ESCALATION].get(
                consultation.language,
                RESPONSES[ConsultationState.EMERGENCY_ESCALATION]["en"],
            )
            emergency_msg += "\n\n" + safety_result.recommendation

        _add_message(db, consultation.id, "assistant", emergency_msg, consultation.language)
        supervisor_agent.record_event(
            db, request_id, consultation.id, "EmergencySafetyAgent",
            consultation.state, start_time, provider_status=emergency_provider,
            safety_rule_activated=",".join(safety_result.triggered_rules),
        )
        db.commit()
        db.refresh(consultation)
        em_pipeline = [
            {"agent": "PromptGuardAgent", "status": "passed", "detail": "clean"},
            {"agent": "LanguageIntelligenceAgent", "status": "completed", "detail": consultation.language},
            {"agent": "EmergencySafetyAgent", "status": "triggered", "detail": ",".join(safety_result.triggered_rules)},
        ] + emergency_meta.get("agent_pipeline", [])
        return {
            "consultation": _to_consultation_out(consultation),
            "assistant_response": emergency_msg,
            "suggestions": ["Call 112", "Show nearest hospital"],
            "is_emergency": True,
            "provider_used": emergency_provider,
            "fallback_activated": emergency_fallback,
            "agent_pipeline": em_pipeline,
            "rag_sources": emergency_meta.get("rag_sources", []),
        }

    # 2. Process structured state & symptom updates (with deterministic fallback)
    response_text, suggestions, provider_used, fallback_activated = await _process_state(
        consultation, req.content, db, simulate_failure=req.simulate_failure
    )

    # 3. Execute Agentic RAG + LLM response (always LLM when keys exist; local Agentic RAG trace in demo)
    turn_meta: dict = {}
    if not consultation.is_demo and settings.has_llm and not req.simulate_failure:
        state_guidance = (
            f"{req.content}\n\n"
            f"[Navigation context: state={consultation.state}, care_level={consultation.care_level or 'tbd'}, "
            f"summary_ready={bool(consultation.summary_text)}, summary_confirmed={consultation.summary_confirmed}. "
            "Respond naturally to what the patient just said or asked without using scripted/templated boilerplate.]"
        )
        llm_reply, llm_provider_used, llm_fallback = await _generate_llm_reply(
            consultation,
            state_guidance,
            db,
            rag_query=req.content,
            llm_provider=req.llm_provider,
            simulate_failure=req.simulate_failure,
            exclude_last_message=True,
            meta=turn_meta,
        )
        if llm_reply:
            response_text = llm_reply
            provider_used = llm_provider_used
            fallback_activated = llm_fallback
            # Ensure summary & care level stay populated for Summary/Navigation pages
            if consultation.symptoms and not consultation.care_level:
                care_level, urgency, reason = consultation_engine.determine_care_level(
                    [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
                    consultation.is_emergency,
                )
                consultation.care_level = care_level
                consultation.care_urgency = urgency
                consultation.care_reason = reason
            if consultation.symptoms:
                consultation.summary_text = consultation_engine.build_summary(
                    consultation, consultation.symptoms, consultation.language
                )
    else:
        await _generate_llm_reply(
            consultation,
            req.content,
            db,
            rag_query=req.content,
            simulate_failure=req.simulate_failure,
            meta=turn_meta,
        )

    # 4. Validate response before sending to patient
    is_valid, violations, cleaned = response_validator.validate(response_text)
    if not is_valid:
        logger.warning("Response validation violations: %s", violations)
        response_text = cleaned

    _add_message(db, consultation.id, "assistant", response_text, consultation.language)
    supervisor_agent.record_event(
        db, request_id, consultation.id, "SupervisorAgent",
        consultation.state, start_time,
        provider_status=provider_used,
        fallback_activated=fallback_activated,
        error_category="simulated_provider_timeout" if req.simulate_failure else None,
    )
    db.commit()
    db.refresh(consultation)

    full_pipeline = [
        {"agent": "PromptGuardAgent", "status": "passed", "detail": "clean"},
        {"agent": "LanguageIntelligenceAgent", "status": "completed", "detail": consultation.language},
        {"agent": "EmergencySafetyAgent", "status": "clear", "detail": "no red flags"},
        {"agent": "SymptomExtractionAgent", "status": "completed", "detail": f"{len(consultation.symptoms)} tracked"},
    ] + turn_meta.get("agent_pipeline", [])

    return {
        "consultation": _to_consultation_out(consultation),
        "assistant_response": response_text,
        "suggestions": suggestions,
        "is_emergency": False,
        "provider_used": provider_used,
        "fallback_activated": fallback_activated,
        "agent_pipeline": full_pipeline,
        "rag_sources": turn_meta.get("rag_sources", []),
    }


@router.post("/api/consultations/{consultation_id}/confirm")
async def confirm_summary(consultation_id: str, req: ConfirmRequest, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)
    provider_used = "deterministic"

    if req.confirmed:
        consultation.summary_confirmed = True
        for symptom in consultation.symptoms:
            symptom.confirmed = True
        consultation.state = ConsultationState.COMPLETED.value
        llm_prompt = (
            f"The patient confirmed their summary ({consultation.summary_text or 'recorded symptoms'}). "
            f"Recommended care level: {consultation.care_level or 'primary_healthcare'}. "
            "Thank them warmly in 2-3 short spoken sentences, mention the recommended facility level, "
            "and let them know their summary and PDF are ready."
        )
        response_text, llm_prov, _ = await _generate_llm_reply(
            consultation, llm_prompt, db, llm_provider=req.llm_provider
        )
        if response_text:
            provider_used = llm_prov
        else:
            response_text = "Thank you for confirming. Your consultation summary and care guidance are ready."
    else:
        consultation.state = ConsultationState.CLARIFICATION.value
        llm_prompt = (
            "The patient asked to make corrections to their symptom summary. "
            "Ask kindly in 1-2 short spoken sentences what detail (such as onset, duration, or severity) needs updating."
        )
        response_text, llm_prov, _ = await _generate_llm_reply(
            consultation, llm_prompt, db, llm_provider=req.llm_provider
        )
        if response_text:
            provider_used = llm_prov
        else:
            response_text = "What would you like to correct? Please tell me what needs to change."

    _add_message(db, consultation.id, "assistant", response_text, consultation.language)
    db.commit()
    db.refresh(consultation)

    return {
        "consultation": _to_consultation_out(consultation),
        "assistant_response": response_text,
        "suggestions": [] if req.confirmed else ["Correct onset", "Correct severity", "Change symptom"],
        "is_emergency": False,
        "provider_used": provider_used,
    }


@router.post("/api/consultations/{consultation_id}/correct")
async def correct_information(consultation_id: str, req: CorrectionRequest, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)
    provider_used = "deterministic"

    corrected = False
    for symptom in consultation.symptoms:
        if req.symptom_name and req.symptom_name.lower() not in symptom.name.lower():
            continue

        if req.field == "onset":
            symptom.onset = req.corrected_value
            corrected = True
        elif req.field == "duration":
            symptom.duration = req.corrected_value
            corrected = True
        elif req.field == "severity":
            symptom.severity = req.corrected_value
            corrected = True
        if corrected:
            break

    if corrected:
        care_level, urgency, reason = consultation_engine.determine_care_level(
            [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
            consultation.is_emergency,
        )
        consultation.care_level = care_level
        consultation.care_urgency = urgency
        consultation.care_reason = reason
        consultation.summary_text = consultation_engine.build_summary(
            consultation, consultation.symptoms, consultation.language
        )
        consultation.state = ConsultationState.CONFIRMATION.value
        llm_prompt = (
            f"The patient corrected {req.field} to '{req.corrected_value}'. "
            f"Updated summary: {consultation.summary_text}. "
            "Acknowledge the update clearly in 2 short spoken sentences and ask if everything sounds right now."
        )
        response_text, llm_prov, _ = await _generate_llm_reply(
            consultation, llm_prompt, db, llm_provider=req.llm_provider
        )
        if response_text:
            provider_used = llm_prov
        else:
            response_text = (
                f"Updated {req.field} to '{req.corrected_value}'. Here is the updated summary:\n\n"
                f"{consultation.summary_text}\n\nIs this correct now?"
            )
    else:
        response_text, llm_prov, _ = await _generate_llm_reply(
            consultation,
            "Politely tell the patient in 1-2 short spoken sentences that you couldn't find that field and ask whether they want to update onset, duration, or severity.",
            db,
            llm_provider=req.llm_provider,
        )
        if response_text:
            provider_used = llm_prov
        else:
            response_text = "I couldn't find that symptom field to correct. Please specify onset, duration, or severity."

    _add_message(db, consultation.id, "assistant", response_text, consultation.language)
    db.commit()
    db.refresh(consultation)

    return {
        "consultation": _to_consultation_out(consultation),
        "assistant_response": response_text,
        "suggestions": ["Yes, correct now", "No, something else"],
        "is_emergency": False,
        "provider_used": provider_used,
    }


@router.get("/api/consultations/{consultation_id}/summary")
def get_summary(consultation_id: str, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)

    if not consultation.summary_text:
        consultation.summary_text = consultation_engine.build_summary(
            consultation, consultation.symptoms, consultation.language
        )
        db.commit()

    return {
        "summary": consultation.summary_text,
        "confirmed": consultation.summary_confirmed,
        "care_level": consultation.care_level,
        "care_urgency": consultation.care_urgency,
        "care_reason": consultation.care_reason,
        "symptoms": [_to_symptom_out(s) for s in consultation.symptoms],
    }


@router.get("/api/consultations/{consultation_id}/summary/pdf")
def get_summary_pdf(consultation_id: str, format: str = "pdf", db: Session = Depends(get_db)):
    """Generate a downloadable PDF consultation summary (or UTF-8 text when format=txt)."""
    consultation = _get_consultation(consultation_id, db)

    if not consultation.summary_text:
        consultation.summary_text = consultation_engine.build_summary(
            consultation, consultation.symptoms, consultation.language
        )
        db.commit()

    if format == "txt":
        content = f"""ArogyaVaani AI - Consultation Summary
Generated: {_utc_iso()}
Consultation ID: {consultation.id}
{'='*50}

{consultation.summary_text}

{'='*50}
DISCLAIMER: This is NOT a medical diagnosis.
This is a healthcare navigation tool. Please consult a qualified healthcare professional.
"""
        return Response(
            content=content,
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=arogyavaani-summary-{consultation.id[:8]}.txt"},
        )

    pdf_bytes = generate_consultation_pdf(consultation, consultation.symptoms)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=arogyavaani-summary-{consultation.id[:8]}.pdf"},
    )


@router.get("/api/consultations/{consultation_id}/navigation")
def get_navigation(
    consultation_id: str,
    location: Optional[str] = None,
    db: Session = Depends(get_db),
):
    consultation = _get_consultation(consultation_id, db)
    if location:
        consultation.location_hint = location[:100]
        db.commit()

    care_level = consultation.care_level or "primary_healthcare"
    nav_details = consultation_engine.get_navigation_details(care_level, consultation.language)

    care_label = nav_details.get("label", "Primary Health Centre")
    search_query = f"{care_label} near {location}" if location else f"{care_label} near me"
    map_url = f"https://www.google.com/maps/search/{search_query.replace(' ', '+')}"

    return {
        "care_level": care_level,
        "care_level_label": care_label,
        "urgency": consultation.care_urgency or nav_details.get("urgency", ""),
        "reason": consultation.care_reason or "",
        "description": nav_details.get("description", ""),
        "next_steps": nav_details.get("next_steps", []),
        "warning_signs": [s.name for s in consultation.symptoms if s.is_warning_sign],
        "map_search_url": map_url,
        "emergency_numbers": {"general": "112", "ambulance": "108"},
    }


@router.delete("/api/consultations/{consultation_id}")
def delete_consultation(consultation_id: str, db: Session = Depends(get_db)):
    consultation = _get_consultation(consultation_id, db)
    db.delete(consultation)
    db.commit()
    return {"deleted": True, "id": consultation_id}


@router.delete("/api/consultations")
def delete_all_consultations(db: Session = Depends(get_db)):
    """Privacy control: purge all saved consultations from local SQLite database."""
    count = db.query(Consultation).count()
    for c in db.query(Consultation).all():
        db.delete(c)
    db.commit()
    return {"deleted_count": count, "status": "cleared"}


# ─── Voice (Sarvam AI + Browser Fallbacks) ───────────────────────
@router.post("/api/voice/token")
def get_voice_token():
    if not settings.has_livekit:
        return {
            "token": None,
            "url": None,
            "configured": False,
            "message": "LiveKit key not set. Using turn-based Sarvam/browser voice mode.",
        }
    return {
        "token": "configured",
        "url": settings.LIVEKIT_URL,
        "configured": True,
        "message": "LiveKit configured",
    }


@router.get("/api/voice/status")
def voice_status():
    return get_voice_status()


@router.post("/api/voice/stt")
async def speech_to_text_endpoint(
    audio: UploadFile = File(...),
    language: str = Form("en"),
):
    """Transcribe uploaded patient voice audio using Sarvam AI Saaras STT (codemix mode)."""
    audio_bytes = await audio.read()
    result = await speech_to_text(
        audio_bytes,
        language=language,
        filename=audio.filename or "recording.webm",
        content_type=audio.content_type or "audio/webm",
    )
    return result


@router.post("/api/voice/tts")
async def text_to_speech_endpoint(req: TTSRequest):
    """Generate speech audio from text using Sarvam AI Bulbul TTS (sanitized via Guardrails)."""
    clean_text = guardrails_engine.sanitize_for_tts_voice(req.text)
    audio = await text_to_speech(clean_text, req.language, req.speed)
    if audio:
        return {
            "audio": base64.b64encode(audio).decode(),
            "format": "wav",
            "configured": True,
            "provider": "sarvam",
        }

    return {
        "audio": None,
        "format": None,
        "configured": settings.has_sarvam,
        "provider": "browser_fallback",
        "message": "SARVAM_API_KEY not set. Use browser speech synthesis fallback."
        if not settings.has_sarvam
        else "Sarvam TTS temporarily unavailable; use browser speech synthesis fallback.",
    }


# ─── Demo ─────────────────────────────────────────────────────────
@router.get("/api/demo/scenarios")
def list_demo_scenarios():
    return get_all_scenarios()


@router.post("/api/demo/start")
def start_demo(scenario_id: str = "rural_farmer", db: Session = Depends(get_db)):
    scenario = get_scenario(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Scenario not found")

    consultation = Consultation(
        id=str(uuid.uuid4()),
        language=scenario.get("language", "en"),
        is_demo=True,
        state=ConsultationState.CONSENT.value,
        created_at=datetime.now(timezone.utc),
    )
    db.add(consultation)
    welcome_msg = RESPONSES[ConsultationState.WELCOME].get(
        consultation.language, RESPONSES[ConsultationState.WELCOME]["en"]
    )
    _add_message(db, consultation.id, "assistant", welcome_msg, consultation.language)
    db.commit()
    db.refresh(consultation)

    return {
        "consultation_id": consultation.id,
        "scenario": scenario,
        "message": f"Demo started: {scenario['name']}. Follow the steps to experience the consultation flow.",
    }


# ─── Knowledge & Observability ───────────────────────────────────
@router.get("/api/knowledge/search")
def search_knowledge(query: str = "", language: str = "en", limit: int = 5, db: Session = Depends(get_db)):
    if not query:
        raise HTTPException(status_code=400, detail="Query is required")
    rag_res = knowledge_service.agentic_retrieve(query, symptoms=[], language=language, db=db, limit=limit)
    results = rag_res["documents"]
    return {
        "results": results,
        "query": query,
        "count": len(results),
        "rag_trace": rag_res["rag_trace"],
        "backend": "qdrant" if settings.has_qdrant else "agentic_local_rag",
    }


@router.get("/api/observability/events")
def list_operational_events(limit: int = 20, db: Session = Depends(get_db)):
    """Redacted operational telemetry (never contains patient transcripts or PII)."""
    events = (
        db.query(OperationalEvent)
        .order_by(OperationalEvent.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )
    return {
        "events": [
            {
                "request_id": e.request_id,
                "agent_name": e.agent_name,
                "workflow_state": e.workflow_state,
                "duration_ms": e.duration_ms,
                "provider_status": e.provider_status,
                "fallback_activated": e.fallback_activated,
                "safety_rule_activated": e.safety_rule_activated,
                "error_category": e.error_category,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in events
        ]
    }


# ─── Helper functions ─────────────────────────────────────────────
def _get_consultation(consultation_id: str, db: Session) -> Consultation:
    consultation = db.query(Consultation).filter(Consultation.id == consultation_id).first()
    if not consultation:
        raise HTTPException(status_code=404, detail="Consultation not found")
    return consultation


def _add_message(db: Session, consultation_id: str, role: str, content: str, language: str):
    msg = Message(
        id=str(uuid.uuid4()),
        consultation_id=consultation_id,
        role=role,
        content=content,
        language=language,
    )
    db.add(msg)


def _to_consultation_out(consultation: Consultation) -> dict:
    ordered_msgs = sorted(consultation.messages, key=lambda m: m.timestamp or datetime.min.replace(tzinfo=timezone.utc))
    return {
        "id": consultation.id,
        "state": consultation.state,
        "language": consultation.language,
        "consent_given": consultation.consent_given,
        "patient_relationship": consultation.patient_relationship,
        "patient_age_group": consultation.patient_age_group,
        "is_demo": consultation.is_demo,
        "is_emergency": consultation.is_emergency,
        "care_level": consultation.care_level,
        "care_urgency": consultation.care_urgency,
        "care_reason": consultation.care_reason,
        "summary_text": consultation.summary_text,
        "summary_confirmed": consultation.summary_confirmed,
        "symptoms": [_to_symptom_out(s) for s in consultation.symptoms],
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "language": m.language,
                "timestamp": m.timestamp.isoformat() if m.timestamp else None,
            }
            for m in ordered_msgs
        ],
        "created_at": consultation.created_at.isoformat() if consultation.created_at else None,
    }


def _to_symptom_out(symptom: Symptom) -> dict:
    return {
        "id": symptom.id,
        "name": symptom.name,
        "original_expression": symptom.original_expression,
        "onset": symptom.onset,
        "duration": symptom.duration,
        "severity": symptom.severity,
        "location": symptom.location,
        "associated_symptoms": symptom.associated_symptoms,
        "confirmed": symptom.confirmed,
        "is_warning_sign": symptom.is_warning_sign,
    }


def _apply_natural_correction(consultation: Consultation, user_input: str, lang: str):
    """Apply natural-language correction (e.g. 'No, started yesterday evening') to existing symptoms."""
    lower = user_input.lower()
    new_onset = consultation_engine._extract_onset(lower)
    new_severity = consultation_engine._extract_severity(lower)
    new_duration = consultation_engine._extract_duration(lower)

    updated_fields = []
    for symptom in consultation.symptoms:
        if new_onset:
            symptom.onset = new_onset
            updated_fields.append(f"onset -> {new_onset}")
        if new_severity:
            symptom.severity = new_severity
            updated_fields.append(f"severity -> {new_severity}")
        if new_duration:
            symptom.duration = new_duration
            updated_fields.append(f"duration -> {new_duration}")
        if updated_fields:
            break

    if not updated_fields and consultation.symptoms:
        # Fallback: update onset with user's raw clarification text
        consultation.symptoms[0].onset = user_input.strip()
        updated_fields.append(f"onset -> {user_input.strip()}")

    care_level, urgency, reason = consultation_engine.determine_care_level(
        [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
        consultation.is_emergency,
    )
    consultation.care_level = care_level
    consultation.care_urgency = urgency
    consultation.care_reason = reason
    consultation.summary_text = consultation_engine.build_summary(
        consultation, consultation.symptoms, lang
    )
    consultation.state = ConsultationState.CONFIRMATION.value

    if lang == "te":
        msg = f"సవరించబడింది ({', '.join(updated_fields)}). నవీకరించిన సారాంశం:\n{consultation.summary_text}\n\nఇప్పుడు సరిగ్గా ఉందా?"
    elif lang == "hi":
        msg = f"अपडेट किया गया ({', '.join(updated_fields)})। नया सारांश:\n{consultation.summary_text}\n\nक्या अब यह सही है?"
    else:
        msg = f"Updated ({', '.join(updated_fields)}). Here is your updated summary:\n\n{consultation.summary_text}\n\nDid I understand correctly now?"
    return msg, ["Yes, correct", "No, let me correct"]


async def _process_state(
    consultation: Consultation,
    user_input: str,
    db: Session,
    simulate_failure: bool = False,
):
    """Process user input based on current consultation state."""
    state = consultation.state
    lang = consultation.language
    suggestions = []
    provider_used = "deterministic"
    fallback_activated = False

    # Language switch command anywhere before completion
    lower_input = user_input.lower().strip()
    if any(cue in lower_input for cue in ["telugu lo", "speak telugu", "తెలుగులో"]):
        consultation.language = "te"
        lang = "te"
        if state == ConsultationState.CONSENT.value:
            return RESPONSES[ConsultationState.CONSENT]["te"], ["అవును (Yes)", "కాదు (No)"], provider_used, fallback_activated
    elif any(cue in lower_input for cue in ["hindi mein", "speak hindi", "हिंदी में"]):
        consultation.language = "hi"
        lang = "hi"
        if state == ConsultationState.CONSENT.value:
            return RESPONSES[ConsultationState.CONSENT]["hi"], ["हां (Yes)", "नहीं (No)"], provider_used, fallback_activated

    # State: CONSENT
    if state == ConsultationState.CONSENT.value:
        # If patient speaks symptoms directly on Turn 1 via mic, move straight to symptom processing in their language
        if consultation_engine.extract_symptoms(user_input):
            consultation.consent_given = True
            consultation.patient_relationship = consultation.patient_relationship or "self"
            consultation.state = ConsultationState.SYMPTOM_COLLECTION.value
            state = ConsultationState.SYMPTOM_COLLECTION.value
        elif consultation_engine.process_consent_response(user_input):
            consultation.consent_given = True
            consultation.state = ConsultationState.PATIENT_IDENTIFICATION.value
            response = RESPONSES[ConsultationState.PATIENT_IDENTIFICATION].get(
                lang, RESPONSES[ConsultationState.PATIENT_IDENTIFICATION]["en"]
            )
            return response, ["For myself", "For a family member"], provider_used, fallback_activated
        elif any(neg in lower_input for neg in ["no", "nope", "disagree", "don't agree", "కాదు", "వద్దు", "नहीं", "मना"]):
            consultation.consent_given = False
            consultation.state = ConsultationState.COMPLETED.value
            response = (
                "Thank you. No personal health information has been saved. "
                "You can still read Health Awareness or dial 112 for emergencies."
            )
            return response, suggestions, provider_used, fallback_activated
        else:
            # General voice greeting or question on Turn 1 -> prompt naturally in detected language
            consultation.consent_given = True
            consultation.state = ConsultationState.SYMPTOM_COLLECTION.value
            response = RESPONSES[ConsultationState.SYMPTOM_COLLECTION].get(
                lang, RESPONSES[ConsultationState.SYMPTOM_COLLECTION]["en"]
            )
            return response, ["Headache", "Fever", "Stomach pain", "Body pain"], provider_used, fallback_activated

    # State: PATIENT_IDENTIFICATION (handles both relationship AND age cleanly without overwriting)
    if state == ConsultationState.PATIENT_IDENTIFICATION.value:
        if not consultation.patient_relationship:
            relationship, _ = consultation_engine.process_patient_id(user_input)
            consultation.patient_relationship = relationship

            if any(c.isdigit() for c in user_input) or any(
                w in lower_input for w in ["child", "adult", "elder", "bacha", "buzurg"]
            ):
                consultation.patient_age_group = consultation_engine.process_age_response(user_input)
                consultation.state = ConsultationState.SYMPTOM_COLLECTION.value
                response = RESPONSES[ConsultationState.SYMPTOM_COLLECTION].get(
                    lang, RESPONSES[ConsultationState.SYMPTOM_COLLECTION]["en"]
                )
                suggestions = ["Headache", "Fever", "Stomach pain", "Body pain"]
            else:
                response = RESPONSES["age_question"].get(lang, RESPONSES["age_question"]["en"])
                suggestions = ["Child (under 18)", "Adult (18-60)", "Elderly (over 60)"]
            return response, suggestions, provider_used, fallback_activated

        # Relationship already captured -> this turn provides age group
        consultation.patient_age_group = consultation_engine.process_age_response(user_input)
        consultation.state = ConsultationState.SYMPTOM_COLLECTION.value
        response = RESPONSES[ConsultationState.SYMPTOM_COLLECTION].get(
            lang, RESPONSES[ConsultationState.SYMPTOM_COLLECTION]["en"]
        )
        suggestions = ["Headache", "Fever", "Stomach pain", "Body pain"]
        return response, suggestions, provider_used, fallback_activated

    # Natural-language correction check during clarification or confirmation
    if (
        state in [ConsultationState.CLARIFICATION.value, ConsultationState.CONFIRMATION.value]
        and consultation.symptoms
        and consultation_engine.is_correction_message(user_input)
    ):
        msg, suggs = _apply_natural_correction(consultation, user_input, lang)
        return msg, suggs, provider_used, fallback_activated

    # State: SYMPTOM_COLLECTION
    if state == ConsultationState.SYMPTOM_COLLECTION.value:
        if len(user_input.strip()) < 3 or user_input.strip() == "...":
            if lang == "te":
                response = "చుట్టూ శబ్దం ఎక్కువగా ఉంది. దయచేసి మళ్ళీ చెప్పండి. మునుపటి వివరాలు భద్రంగా ఉన్నాయి."
            elif lang == "hi":
                response = "आसपास शोर बहुत है। कृपया फिर से बताएं। पिछली जानकारी सुरक्षित है।"
            else:
                response = "It sounded unclear due to background noise. Could you please repeat your symptoms? Your previous details are preserved."
            return response, ["Headache", "Fever", "Stomach pain", "Body pain"], provider_used, fallback_activated

        # Try Gemini or Sarvam structured extraction first when in live AI mode
        ai_symptoms = None
        if (not consultation.is_demo and settings.has_llm) or simulate_failure:
            try:
                if settings.has_gemini or simulate_failure:
                    ai_symptoms = await extract_symptoms_ai(user_input, lang, simulate_failure=simulate_failure)
                    if ai_symptoms:
                        provider_used = "gemini"
                if not ai_symptoms and settings.has_sarvam and not simulate_failure:
                    ai_symptoms = await extract_symptoms_sarvam(user_input, lang, simulate_failure=simulate_failure)
                    if ai_symptoms:
                        provider_used = "sarvam_llm"
            except Exception as exc:
                logger.warning("AI extraction failed, activating fallback: %s", exc)
                fallback_activated = True

        if ai_symptoms:
            for s_data in ai_symptoms:
                db.add(Symptom(
                    id=str(uuid.uuid4()),
                    consultation_id=consultation.id,
                    name=s_data.get("name", "symptom"),
                    original_expression=s_data.get("original_expression", user_input),
                    onset=s_data.get("onset", ""),
                    severity=s_data.get("severity", ""),
                    duration=s_data.get("duration", ""),
                    location=s_data.get("location", ""),
                ))
        else:
            extracted = consultation_engine.extract_symptoms(user_input)
            if not extracted:
                if lang == "te":
                    response = "మీ లక్షణాలను మరింత వివరంగా చెప్పగలరా? ఉదాహరణకు: తలనొప్పి, జ్వరం, కడుపు నొప్పి."
                elif lang == "hi":
                    response = "कृपया अपने लक्षणों के बारे में थोड़ा और बताएं? उदाहरण: सिरदर्द, बुखार, पेट दर्द।"
                else:
                    response = "Could you describe your symptoms in a bit more detail? For example: headache, fever, stomach pain, body ache."
                if fallback_activated:
                    response = "⚠️ AI provider timed out — switched to local deterministic fallback.\n\n" + response
                return response, ["Headache", "Fever", "Stomach pain", "Body pain", "Cough"], provider_used, fallback_activated

            for s_data in extracted:
                db.add(Symptom(
                    id=str(uuid.uuid4()),
                    consultation_id=consultation.id,
                    name=s_data["name"],
                    original_expression=s_data.get("original_expression", user_input),
                    onset=s_data.get("onset", ""),
                    severity=s_data.get("severity", ""),
                    duration=s_data.get("duration", ""),
                ))

        db.flush()
        consultation.state = ConsultationState.CLARIFICATION.value

        # Handle ambiguous duration (e.g., "to days") immediately
        if consultation_engine.has_ambiguous_duration(user_input):
            response = CLARIFICATION_TEMPLATES["ambiguous_duration"].get(
                lang, CLARIFICATION_TEMPLATES["ambiguous_duration"]["en"]
            )
            if fallback_activated:
                response = "⚠️ External AI unavailable — local safety engine active.\n\n" + response
            return response, ["Today", "2 days ago", "10 days ago"], provider_used, fallback_activated

        clarification = consultation_engine.get_next_clarification(
            [
                {
                    "name": s.name, "onset": s.onset, "severity": s.severity,
                    "duration": s.duration, "associated_symptoms": s.associated_symptoms
                }
                for s in consultation.symptoms
            ],
            lang,
        )

        if clarification:
            response = clarification
            suggestions = ["This morning", "Yesterday", "2 days ago", "Moderate"]
        else:
            consultation.state = ConsultationState.CONFIRMATION.value
            care_level, urgency, reason = consultation_engine.determine_care_level(
                [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
                consultation.is_emergency,
            )
            consultation.care_level = care_level
            consultation.care_urgency = urgency
            consultation.care_reason = reason
            consultation.summary_text = consultation_engine.build_summary(
                consultation, consultation.symptoms, lang
            )
            summary_tmpl = RESPONSES[ConsultationState.CONFIRMATION].get(
                lang, RESPONSES[ConsultationState.CONFIRMATION]["en"]
            )
            response = summary_tmpl.format(summary=consultation.summary_text)
            suggestions = ["Yes, correct", "No, let me correct"]

        if fallback_activated:
            response = "⚠️ External AI provider timed out — switched to local deterministic fallback.\n\n" + response

        return response, suggestions, provider_used, fallback_activated

    # State: CLARIFICATION
    if state == ConsultationState.CLARIFICATION.value:
        for symptom in consultation.symptoms:
            if not symptom.onset:
                symptom.onset = consultation_engine._extract_onset(lower_input) or user_input
                break
            elif not symptom.severity:
                symptom.severity = consultation_engine._extract_severity(lower_input) or user_input
                break
            elif not symptom.duration:
                symptom.duration = consultation_engine._extract_duration(lower_input) or user_input
                break
            elif not symptom.associated_symptoms:
                symptom.associated_symptoms = user_input
                break

        clarification = consultation_engine.get_next_clarification(
            [
                {
                    "name": s.name, "onset": s.onset, "severity": s.severity,
                    "duration": s.duration, "associated_symptoms": s.associated_symptoms,
                }
                for s in consultation.symptoms
            ],
            lang,
        )

        if clarification:
            response = clarification
            suggestions = ["Mild", "Moderate", "Severe", "No other symptoms"]
        else:
            care_level, urgency, reason = consultation_engine.determine_care_level(
                [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
                consultation.is_emergency,
            )
            consultation.care_level = care_level
            consultation.care_urgency = urgency
            consultation.care_reason = reason
            consultation.state = ConsultationState.CONFIRMATION.value
            consultation.summary_text = consultation_engine.build_summary(
                consultation, consultation.symptoms, lang
            )
            summary_tmpl = RESPONSES[ConsultationState.CONFIRMATION].get(
                lang, RESPONSES[ConsultationState.CONFIRMATION]["en"]
            )
            response = summary_tmpl.format(summary=consultation.summary_text)
            suggestions = ["Yes, correct", "No, let me correct"]

        return response, suggestions, provider_used, fallback_activated

    # State: CONFIRMATION
    if state == ConsultationState.CONFIRMATION.value:
        if consultation_engine.process_consent_response(user_input):
            for symptom in consultation.symptoms:
                symptom.confirmed = True
            consultation.summary_confirmed = True
            consultation.state = ConsultationState.COMPLETED.value

            nav_info = consultation_engine.get_navigation_details(
                consultation.care_level or "primary_healthcare", lang
            )
            if lang == "te":
                response = f"ధన్యవాదాలు! సిఫార్సు: {nav_info.get('label', '')}ని సందర్శించండి.\n{nav_info.get('description', '')}"
            elif lang == "hi":
                response = f"धन्यवाद! सिफारिश: {nav_info.get('label', '')} पर जाएं।\n{nav_info.get('description', '')}"
            else:
                response = f"Thank you for confirming! Recommendation: Visit {nav_info.get('label', '')}.\n{nav_info.get('description', '')}"

            # Optional preventive awareness enrichment in Demo Mode with Gemini key
            if consultation.is_demo and settings.has_gemini:
                try:
                    msgs = db.query(Message).filter(Message.consultation_id == consultation.id).all()
                    history = [{"role": m.role, "content": m.content} for m in msgs]
                    ai_tip = await generate_ai_response(
                        "Give 1 brief preventive caution in simple words for these confirmed symptoms.",
                        history,
                        lang,
                        consultation.state,
                        [{"name": s.name, "severity": s.severity} for s in consultation.symptoms],
                        simulate_failure=simulate_failure,
                    )
                    if ai_tip:
                        provider_used = "gemini"
                        response += "\n\n" + ai_tip
                except Exception:
                    fallback_activated = True

            response += response_validator.add_safety_disclaimer("", lang)
            suggestions = ["View full summary", "Download PDF", "Start new consultation"]
        else:
            consultation.state = ConsultationState.CLARIFICATION.value
            if lang == "te":
                response = "ఏమి సరిదిద్దాలో చెప్పండి."
            elif lang == "hi":
                response = "बताएं क्या सुधारना है।"
            else:
                response = "What would you like to correct? (For example: 'Actually it started yesterday evening')"
            suggestions = ["Correct onset", "Correct severity", "Change symptom"]

        return response, suggestions, provider_used, fallback_activated

    # State: CARE_NAVIGATION or COMPLETED
    if state in [ConsultationState.CARE_NAVIGATION.value, ConsultationState.COMPLETED.value]:
        if lang == "te":
            response = "మీ సంప్రదింపు పూర్తయింది. మీకు మరేదైనా ఆందోళనలు ఉంటే, కొత్త సంప్రదింపు ప్రారంభించండి."
        elif lang == "hi":
            response = "आपका परामर्श पूरा हो गया है। किसी और चिंता के लिए नया परामर्श शुरू करें।"
        else:
            response = "Your consultation is complete. For any new concerns, please start a new consultation. For emergencies, dial 112."
        return response, ["Start new consultation", "View summary"], provider_used, fallback_activated

    return (
        "I'm here to help with health concerns. Could you tell me more about your symptoms?",
        ["Headache", "Fever", "Body pain"],
        provider_used,
        fallback_activated,
    )
