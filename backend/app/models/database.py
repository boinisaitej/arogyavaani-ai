"""
ArogyaVaani AI - Database Models
SQLite-backed models for consultations, symptoms, messages, knowledge, and redacted operational events.
"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from enum import Enum

Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ConsultationState(str, Enum):
    WELCOME = "WELCOME"
    CONSENT = "CONSENT"
    PATIENT_IDENTIFICATION = "PATIENT_IDENTIFICATION"
    SYMPTOM_COLLECTION = "SYMPTOM_COLLECTION"
    SAFETY_SCREENING = "SAFETY_SCREENING"
    CLARIFICATION = "CLARIFICATION"
    CONFIRMATION = "CONFIRMATION"
    CARE_NAVIGATION = "CARE_NAVIGATION"
    SUMMARY = "SUMMARY"
    COMPLETED = "COMPLETED"
    EMERGENCY_ESCALATION = "EMERGENCY_ESCALATION"


class CareLevel(str, Enum):
    SELF_CARE = "self_care"
    ASHA_WORKER = "asha_worker"
    PRIMARY_HEALTHCARE = "primary_healthcare"
    GENERAL_PHYSICIAN = "general_physician"
    SPECIALIST = "specialist"
    URGENT_FACILITY = "urgent_facility"
    EMERGENCY_HOSPITAL = "emergency_hospital"


class Consultation(Base):
    __tablename__ = "consultations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime(timezone=True), default=utc_now)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)
    state = Column(String, default=ConsultationState.WELCOME.value)
    language = Column(String, default="en")
    consent_given = Column(Boolean, default=False)
    patient_relationship = Column(String, default="")  # self, family_member, other
    patient_age_group = Column(String, default="")  # child, adult, elderly
    is_demo = Column(Boolean, default=False)
    is_emergency = Column(Boolean, default=False)
    care_level = Column(String, nullable=True)
    care_urgency = Column(String, nullable=True)
    care_reason = Column(String, nullable=True)
    summary_text = Column(Text, nullable=True)
    summary_confirmed = Column(Boolean, default=False)
    location_hint = Column(String, nullable=True)

    symptoms = relationship("Symptom", back_populates="consultation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="consultation", cascade="all, delete-orphan")


class Symptom(Base):
    __tablename__ = "symptoms"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    consultation_id = Column(String, ForeignKey("consultations.id"))
    name = Column(String)
    original_expression = Column(Text, default="")
    onset = Column(String, default="")
    duration = Column(String, default="")
    severity = Column(String, default="")  # mild, moderate, severe
    location = Column(String, default="")
    associated_symptoms = Column(Text, default="")
    confirmed = Column(Boolean, default=False)
    is_warning_sign = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utc_now)

    consultation = relationship("Consultation", back_populates="symptoms")


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    consultation_id = Column(String, ForeignKey("consultations.id"))
    role = Column(String)  # user, assistant, system
    content = Column(Text)
    language = Column(String, default="en")
    timestamp = Column(DateTime(timezone=True), default=utc_now)
    metadata_json = Column(Text, nullable=True)

    consultation = relationship("Consultation", back_populates="messages")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String)
    source_url = Column(String, default="")
    content = Column(Text)
    language = Column(String, default="en")
    tags = Column(Text, default="")
    review_status = Column(String, default="curated")
    created_at = Column(DateTime(timezone=True), default=utc_now)


class OperationalEvent(Base):
    """Redacted operational audit event. Never stores raw patient transcripts or PII."""
    __tablename__ = "operational_events"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    request_id = Column(String, index=True)
    consultation_id = Column(String, index=True, nullable=True)
    agent_name = Column(String)
    workflow_state = Column(String)
    duration_ms = Column(Integer, default=0)
    provider_status = Column(String, default="local")
    fallback_activated = Column(Boolean, default=False)
    safety_rule_activated = Column(String, nullable=True)
    error_category = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now)
