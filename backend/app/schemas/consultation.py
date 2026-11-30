"""
ArogyaVaani AI - Pydantic Schemas for API request/response validation
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from enum import Enum
from datetime import datetime


class LanguageCode(str, Enum):
    ENGLISH = "en"
    HINDI = "hi"
    TELUGU = "te"
    TAMIL = "ta"
    KANNADA = "kn"


class ConsultationCreate(BaseModel):
    language: str = "en"
    is_demo: bool = False
    demo_scenario: Optional[str] = None
    llm_provider: Optional[str] = None


class ConsentRequest(BaseModel):
    consent_given: bool
    llm_provider: Optional[str] = None


class MessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)
    language: Optional[str] = None
    simulate_failure: bool = False
    llm_provider: Optional[str] = None


class CorrectionRequest(BaseModel):
    field: str  # e.g. "onset", "duration", "severity"
    symptom_name: Optional[str] = None
    corrected_value: str = Field(..., min_length=1, max_length=200)
    llm_provider: Optional[str] = None


class ConfirmRequest(BaseModel):
    confirmed: bool
    llm_provider: Optional[str] = None


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=2500)
    language: str = "en"
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    original_expression: str
    onset: str
    duration: str
    severity: str
    location: str
    associated_symptoms: str
    confirmed: bool
    is_warning_sign: bool


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    language: str
    timestamp: Optional[datetime] = None


class ConsultationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    state: str
    language: str
    consent_given: bool
    patient_relationship: str
    patient_age_group: str
    is_demo: bool
    is_emergency: bool
    care_level: Optional[str]
    care_urgency: Optional[str]
    care_reason: Optional[str]
    summary_text: Optional[str]
    summary_confirmed: bool
    symptoms: List[SymptomOut] = []
    messages: List[MessageOut] = []
    created_at: Optional[datetime] = None


class ConsultationResponse(BaseModel):
    consultation: ConsultationOut
    message: Optional[MessageOut] = None
    assistant_response: Optional[str] = None
    voice_url: Optional[str] = None
    suggestions: List[str] = []
    is_emergency: bool = False
    provider_used: str = "deterministic"
    fallback_activated: bool = False


class HealthResponse(BaseModel):
    status: str
    version: str
    mode: str
    database: str
    timestamp: str


class ConfigStatusResponse(BaseModel):
    app_name: str
    version: str
    mode: str
    mode_label: str
    services: dict


class LanguageInfo(BaseModel):
    code: str
    name: str
    native_name: str
    supported: bool


class DemoScenario(BaseModel):
    id: str
    name: str
    description: str
    language: str
    steps: List[dict]


class KnowledgeSearchRequest(BaseModel):
    query: str
    language: str = "en"
    limit: int = 5


class KnowledgeResult(BaseModel):
    title: str
    content: str
    source: str
    relevance: float


class NavigationResult(BaseModel):
    care_level: str
    care_level_label: str
    urgency: str
    reason: str
    warning_signs: List[str]
    precautions: List[str]
    next_steps: List[str]
    map_search_url: Optional[str] = None


class VoiceTokenResponse(BaseModel):
    token: Optional[str] = None
    url: Optional[str] = None
    configured: bool
    message: str
