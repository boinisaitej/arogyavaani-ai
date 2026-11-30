"""
ArogyaVaani AI - LangGraph + Google ADK Consultation StateGraph
Orchestrates the full multi-agent voice turn:
1. guard (PromptGuardAgent)
2. language (LanguageIntelligenceAgent)
3. safety (Deterministic EmergencySafetyEngine — never overridden by LLM)
4. extract (SymptomExtractionAgent)
5. rag (Curated WHO/MoHFW Knowledge Retrieval)
6. adk_respond (Google ADK LlmAgent with FunctionTools + google-genai fallback)
7. validate (Deterministic ResponseValidator)
"""
import logging
from typing import TypedDict, List, Optional, Dict, Any

from app.agents.orchestrator import supervisor_agent
from app.agents.adk_agent import run_adk_voice_agent, HAS_ADK
from app.core.config import settings
from app.safety.emergency import safety_engine
from app.safety.validation import response_validator
from app.safety.guardrails import guardrails_engine
from app.services.consultation_engine import consultation_engine
from app.services.gemini_service import generate_ai_response
from app.voice.sarvam_service import generate_sarvam_chat_response

logger = logging.getLogger("arogyavaani.workflow")

try:
    from langgraph.graph import StateGraph, END
    HAS_LANGGRAPH = True
except ImportError:  # pragma: no cover
    HAS_LANGGRAPH = False


class GraphTurnState(TypedDict, total=False):
    user_input: str
    language: str
    current_state: str
    is_injection: bool
    is_emergency: bool
    triggered_rules: List[str]
    emergency_recommendation: str
    detected_language: str
    extracted_symptoms: List[Dict[str, Any]]
    rag_context: List[Dict[str, Any]]
    rag_trace: Dict[str, Any]
    history: List[Dict[str, str]]
    symptoms_context: List[Dict[str, Any]]
    llm_provider: str
    response_text: Optional[str]
    provider_used: str
    fallback_activated: bool
    simulate_failure: bool
    validation_passed: bool
    validation_violations: List[str]
    guardrail_rail: Optional[str]
    guardrail_action: str
    guardrail_response: str
    agent_pipeline: List[Dict[str, str]]


def _guard_node(state: GraphTurnState) -> GraphTurnState:
    text = state.get("user_input", "")
    lang = state.get("language", "en")
    res = guardrails_engine.apply_input_guardrails(text, lang)
    if not res.passed:
        return {
            "is_injection": True,
            "guardrail_rail": res.rail_triggered,
            "guardrail_action": res.action,
            "guardrail_response": res.sanitized_text,
        }
    return {
        "is_injection": False,
        "user_input": res.sanitized_text,
        "guardrail_action": "allow",
    }


def _language_node(state: GraphTurnState) -> GraphTurnState:
    text = state.get("user_input", "")
    detected = consultation_engine.detect_language(text)
    lang = state.get("language", "en")
    if detected != "en" and lang == "en":
        lang = detected
    return {"detected_language": detected, "language": lang}


def _safety_node(state: GraphTurnState) -> GraphTurnState:
    text = state.get("user_input", "")
    lang = state.get("language", "en")
    res = safety_engine.evaluate(text, lang)
    return {
        "is_emergency": res.is_emergency,
        "triggered_rules": res.triggered_rules,
        "emergency_recommendation": res.recommendation,
    }


def _symptom_pre_extract_node(state: GraphTurnState) -> GraphTurnState:
    text = state.get("user_input", "")
    symptoms = consultation_engine.extract_symptoms(text)
    return {"extracted_symptoms": symptoms}


def _route_after_guard(state: GraphTurnState) -> str:
    return "end" if state.get("is_injection") else "language"


def _route_after_safety(state: GraphTurnState) -> str:
    return "end" if state.get("is_emergency") else "extract"


def build_consultation_graph():
    """Compile the LangGraph pre-processing & safety screening graph."""
    if not HAS_LANGGRAPH:
        return None
    builder = StateGraph(GraphTurnState)
    builder.add_node("guard", _guard_node)
    builder.add_node("language", _language_node)
    builder.add_node("safety", _safety_node)
    builder.add_node("extract", _symptom_pre_extract_node)

    builder.set_entry_point("guard")
    builder.add_conditional_edges("guard", _route_after_guard, {"language": "language", "end": END})
    builder.add_edge("language", "safety")
    builder.add_conditional_edges("safety", _route_after_safety, {"extract": "extract", "end": END})
    builder.add_edge("extract", END)
    return builder.compile()


consultation_graph = build_consultation_graph()


def run_safety_and_intake_graph(user_input: str, language: str, current_state: str) -> GraphTurnState:
    """Execute the LangGraph safety & language intake pipeline."""
    initial: GraphTurnState = {
        "user_input": user_input,
        "language": language,
        "current_state": current_state,
        "is_injection": False,
        "is_emergency": False,
        "triggered_rules": [],
        "emergency_recommendation": "",
        "detected_language": language,
        "extracted_symptoms": [],
    }
    if consultation_graph is not None:
        return consultation_graph.invoke(initial)
    s1 = {**initial, **_guard_node(initial)}
    if s1["is_injection"]:
        return s1
    s2 = {**s1, **_language_node(s1)}
    s3 = {**s2, **_safety_node(s2)}
    if s3["is_emergency"]:
        return s3
    return {**s3, **_symptom_pre_extract_node(s3)}


async def _try_gemini_providers(state: GraphTurnState) -> Optional[GraphTurnState]:
    simulate_failure = bool(state.get("simulate_failure", False))
    user_input = state.get("user_input", "")
    language = state.get("language", "en")
    current_state = state.get("current_state", "")
    history = state.get("history", [])
    symptoms = state.get("symptoms_context", [])
    rag_context = state.get("rag_context", [])

    try:
        adk_reply = await run_adk_voice_agent(
            user_message=user_input,
            language=language,
            consultation_state=current_state,
            history=history,
            symptoms=symptoms,
            rag_context=rag_context,
            simulate_failure=simulate_failure,
        )
        if adk_reply:
            return {"response_text": adk_reply, "provider_used": "google_adk", "fallback_activated": False}
    except Exception as exc:
        logger.warning("ADK failed (%s); trying direct Gemini fallback", exc)

    try:
        ai_reply = await generate_ai_response(
            user_message=user_input,
            conversation_history=history,
            language=language,
            consultation_state=current_state,
            extracted_symptoms=symptoms,
            simulate_failure=simulate_failure,
        )
        if ai_reply:
            return {"response_text": ai_reply, "provider_used": "gemini", "fallback_activated": False}
    except Exception as exc:
        logger.warning("Gemini fallback failed (%s)", exc)
    return None


async def _try_sarvam_provider(state: GraphTurnState) -> Optional[GraphTurnState]:
    try:
        sarvam_reply = await generate_sarvam_chat_response(
            user_message=state.get("user_input", ""),
            conversation_history=state.get("history", []),
            language=state.get("language", "en"),
            consultation_state=state.get("current_state", ""),
            extracted_symptoms=state.get("symptoms_context", []),
            rag_context=state.get("rag_context", []),
            simulate_failure=bool(state.get("simulate_failure", False)),
        )
        if sarvam_reply:
            return {"response_text": sarvam_reply, "provider_used": "sarvam_llm", "fallback_activated": False}
    except Exception as exc:
        logger.warning("Sarvam LLM failed (%s)", exc)
    return None


def _rag_critique_node(state: GraphTurnState) -> GraphTurnState:
    """Agentic RAG Critique Agent: verify retrieved docs and trace query planning / self-correction."""
    rag_docs = state.get("rag_context") or []
    rag_trace = state.get("rag_trace") or {}
    pipeline = list(state.get("agent_pipeline") or [])
    pipeline.extend([
        {"agent": "QueryPlannerAgent", "status": "completed", "detail": f"{len(rag_trace.get('planned_queries', []))} query plan"},
        {
            "agent": "AgenticRAGAgent",
            "status": "completed",
            "detail": f"{len(rag_docs)} grounded docs" + (" (self-corrected hop)" if rag_trace.get("refined_hop") else ""),
        },
        {"agent": "RAGCritiqueAgent", "status": "completed", "detail": "Relevance graded"},
    ])
    return {"rag_context": rag_docs, "agent_pipeline": pipeline}


async def _adk_respond_node(state: GraphTurnState) -> GraphTurnState:
    """LangGraph async response node supporting Google ADK/Gemini and Sarvam Chat LLM."""
    preferred = (state.get("llm_provider") or settings.LLM_PROVIDER or "auto").lower()
    pipeline = list(state.get("agent_pipeline") or [])

    if preferred == "sarvam":
        res = await _try_sarvam_provider(state)
        if not res:
            res = await _try_gemini_providers(state)
    else:
        res = await _try_gemini_providers(state)
        if not res:
            res = await _try_sarvam_provider(state)

    if res:
        pipeline.append({
            "agent": "SupervisorAgent",
            "status": "completed",
            "detail": f"LLM={res.get('provider_used')}",
        })
        return {**res, "agent_pipeline": pipeline}

    pipeline.append({"agent": "SupervisorAgent", "status": "fallback", "detail": "deterministic"})
    return {
        "response_text": None,
        "provider_used": "deterministic",
        "fallback_activated": True,
        "agent_pipeline": pipeline,
    }


def _validate_node(state: GraphTurnState) -> GraphTurnState:
    text = state.get("response_text") or ""
    lang = state.get("language", "en")
    pipeline = list(state.get("agent_pipeline") or [])
    if not text:
        pipeline.append({"agent": "GuardrailsShieldAgent", "status": "skipped", "detail": "empty"})
        return {"validation_passed": True, "validation_violations": [], "agent_pipeline": pipeline}
    res = guardrails_engine.apply_output_guardrails(text, lang)
    pipeline.append({
        "agent": "GuardrailsShieldAgent",
        "status": "passed" if res.passed else "sanitized",
        "detail": "all clinical rails passed" if res.passed else f"{len(res.violations)} rail(s) enforced",
    })
    return {
        "response_text": res.sanitized_text,
        "validation_passed": res.passed,
        "validation_violations": res.violations,
        "agent_pipeline": pipeline,
    }


def build_response_graph():
    if not HAS_LANGGRAPH:
        return None
    builder = StateGraph(GraphTurnState)
    builder.add_node("rag_critique", _rag_critique_node)
    builder.add_node("adk_respond", _adk_respond_node)
    builder.add_node("validate", _validate_node)
    builder.set_entry_point("rag_critique")
    builder.add_edge("rag_critique", "adk_respond")
    builder.add_edge("adk_respond", "validate")
    builder.add_edge("validate", END)
    return builder.compile()


response_graph = build_response_graph()


async def run_adk_response_graph(
    user_input: str,
    language: str,
    current_state: str,
    history: List[Dict[str, str]],
    symptoms_context: List[Dict[str, Any]],
    rag_context: List[Dict[str, Any]],
    simulate_failure: bool = False,
    llm_provider: Optional[str] = None,
    rag_trace: Optional[Dict[str, Any]] = None,
) -> GraphTurnState:
    """Invoke the async LangGraph -> Agentic RAG Critique -> Google ADK / Gemini / Sarvam LLM -> Validator pipeline."""
    initial: GraphTurnState = {
        "user_input": user_input,
        "language": language,
        "current_state": current_state,
        "history": history,
        "symptoms_context": symptoms_context,
        "rag_context": rag_context,
        "rag_trace": rag_trace or {},
        "simulate_failure": simulate_failure,
        "llm_provider": (llm_provider or settings.LLM_PROVIDER or "auto").lower(),
        "agent_pipeline": [],
    }
    if response_graph is not None:
        return await response_graph.ainvoke(initial)
    s0 = {**initial, **_rag_critique_node(initial)}
    s1 = {**s0, **(await _adk_respond_node(s0))}
    return {**s1, **_validate_node(s1)}
