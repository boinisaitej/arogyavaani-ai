"""
ArogyaVaani AI - MCP (Model Context Protocol) Server
Exposes rural healthcare navigation, safety screening, RAG knowledge,
care routing, and Sarvam AI voice synthesis as standard MCP tools.
Run via: python -m app.mcp.server
"""
import asyncio
import base64
from typing import List, Dict, Any

try:
    from mcp.server.mcpserver import MCPServer
    mcp = MCPServer("arogyavaani-healthcare-mcp")
except ImportError:  # pragma: no cover
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("arogyavaani-healthcare-mcp")

from app.core.config import settings
from app.database.session import SessionLocal, init_db
from app.safety.emergency import safety_engine
from app.services.consultation_engine import consultation_engine
from app.rag.knowledge_service import knowledge_service
from app.voice.sarvam_service import text_to_speech

MCP_TOOL_CATALOG = [
    {"name": "screen_emergency_symptoms", "description": "Deterministic red-flag emergency screening (EN/HI/TE)."},
    {"name": "extract_patient_symptoms", "description": "Extract symptoms, onset, severity, and duration from multilingual speech."},
    {"name": "search_rural_health_knowledge", "description": "Search curated WHO/MoHFW/NHM rural healthcare guidance."},
    {"name": "recommend_care_navigation", "description": "Recommend ASHA/PHC/CHC/112 care level without diagnosing."},
    {"name": "synthesize_sarvam_speech", "description": "Generate Indian-language spoken audio via Sarvam AI Bulbul TTS."},
]


@mcp.tool()
def screen_emergency_symptoms(text: str, language: str = "en") -> Dict[str, Any]:
    """Screen patient-reported text for life-threatening emergency warning signs."""
    res = safety_engine.evaluate(text, language)
    return {
        "is_emergency": res.is_emergency,
        "triggered_rules": res.triggered_rules,
        "confidence": res.confidence,
        "recommendation": res.recommendation,
        "warning_signs": res.warning_signs,
    }


@mcp.tool()
def extract_patient_symptoms(text: str) -> List[Dict[str, Any]]:
    """Extract patient-reported symptoms, onset, severity, and duration from natural speech."""
    return consultation_engine.extract_symptoms(text)


@mcp.tool()
def search_rural_health_knowledge(query: str, language: str = "en", limit: int = 3) -> List[Dict[str, Any]]:
    """Retrieve curated WHO, MoHFW, and NHM preventive health guidance."""
    init_db()
    db = SessionLocal()
    try:
        return knowledge_service.search(query, language, db, limit=limit)
    finally:
        db.close()


@mcp.tool()
def recommend_care_navigation(
    symptoms_csv: str,
    is_emergency: bool = False,
    severity: str = "moderate",
    language: str = "en",
) -> Dict[str, Any]:
    """Recommend an appropriate care destination (ASHA, PHC, CHC, or 112 Emergency)."""
    symptoms = [{"name": s.strip(), "severity": severity} for s in symptoms_csv.split(",") if s.strip()]
    care_level, urgency, reason = consultation_engine.determine_care_level(symptoms, is_emergency)
    details = consultation_engine.get_navigation_details(care_level, language)
    return {
        "care_level": care_level,
        "urgency": urgency,
        "reason": reason,
        "details": details,
    }


@mcp.tool()
async def synthesize_sarvam_speech(text: str, language: str = "en", speed: float = 1.0) -> Dict[str, Any]:
    """Synthesize spoken audio using Sarvam AI Bulbul TTS (when SARVAM_API_KEY is configured)."""
    if not settings.has_sarvam:
        return {"configured": False, "audio_base64": None, "message": "SARVAM_API_KEY not set"}
    audio = await text_to_speech(text, language, speed)
    if not audio:
        return {"configured": True, "audio_base64": None, "message": "Sarvam TTS failed"}
    return {
        "configured": True,
        "format": "wav",
        "audio_base64": base64.b64encode(audio).decode(),
    }


def get_mcp_status() -> Dict[str, Any]:
    return {
        "configured": True,
        "server_name": "arogyavaani-healthcare-mcp",
        "transport": "stdio",
        "tool_count": len(MCP_TOOL_CATALOG),
        "tools": MCP_TOOL_CATALOG,
        "status_message": f"{len(MCP_TOOL_CATALOG)} MCP tools ready",
    }


if __name__ == "__main__":
    mcp.run()
