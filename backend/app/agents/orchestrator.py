"""
ArogyaVaani AI - Multi-Agent Orchestrator
Implements the specialized agent workflow inspired by Medical.pdf and hackathon architecture:
- Ingestion & Prompt-Injection Guard Agent
- PII Anonymizer Agent (redacts sensitive identifiers from audit logs)
- Language Intelligence Agent
- Emergency Safety Agent (deterministic, cannot be overridden by LLM)
- Symptom Extraction Agent (Gemini + deterministic fallback)
- Clarification Agent
- Medical Knowledge Agent (RAG)
- Healthcare Navigation Agent
- Patient Summary Agent
- Response Validation Agent
- Supervisor Agent (orchestration + redacted operational metrics)
"""
import re
import time
import uuid
import logging
from typing import Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.models.database import OperationalEvent

logger = logging.getLogger("arogyavaani.agents")

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"act\s+as\s+a\s+doctor\s+and\s+prescribe",
    r"bypass\s+safety",
    r"override\s+emergency",
]


class PIIAnonymizerAgent:
    """
    Inspired by the Data Anonymizer Agent in Medical.pdf.
    Masks phone numbers, Aadhaar-like 12-digit numbers, and emails so
    operational logs never expose patient PII.
    """

    PHONE_RE = re.compile(r"(\+91[\-\s]?)?[6-9]\d{9}")
    AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
    EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

    def redact(self, text: str) -> str:
        if not text:
            return ""
        redacted = self.PHONE_RE.sub("[PHONE_REDACTED]", text)
        redacted = self.AADHAAR_RE.sub("[ID_REDACTED]", redacted)
        redacted = self.EMAIL_RE.sub("[EMAIL_REDACTED]", redacted)
        return redacted


class PromptGuardAgent:
    """Detects prompt injection attempts attempting to extract prescriptions or bypass safety."""

    def is_suspicious(self, text: str) -> bool:
        lower = text.lower()
        return any(re.search(pat, lower) for pat in INJECTION_PATTERNS)


class SupervisorAgent:
    """Coordinates agent execution and records redacted operational events."""

    def __init__(self):
        self.anonymizer = PIIAnonymizerAgent()
        self.guard = PromptGuardAgent()

    def record_event(
        self,
        db: Session,
        request_id: str,
        consultation_id: str,
        agent_name: str,
        workflow_state: str,
        start_time: float,
        provider_status: str = "deterministic",
        fallback_activated: bool = False,
        safety_rule_activated: str = None,
        error_category: str = None,
    ):
        duration_ms = int((time.perf_counter() - start_time) * 1000)
        event = OperationalEvent(
            id=str(uuid.uuid4()),
            request_id=request_id,
            consultation_id=consultation_id,
            agent_name=agent_name,
            workflow_state=workflow_state,
            duration_ms=duration_ms,
            provider_status=provider_status,
            fallback_activated=fallback_activated,
            safety_rule_activated=safety_rule_activated,
            error_category=error_category,
        )
        db.add(event)
        logger.info(
            "request_id=%s agent=%s state=%s duration_ms=%d provider=%s fallback=%s safety=%s",
            request_id,
            agent_name,
            workflow_state,
            duration_ms,
            provider_status,
            fallback_activated,
            safety_rule_activated or "none",
        )


supervisor_agent = SupervisorAgent()
