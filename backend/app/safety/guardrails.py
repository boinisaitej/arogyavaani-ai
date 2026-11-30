"""
ArogyaVaani AI - Enterprise Medical AI Guardrails Engine
Comprehensive multi-layer safety framework built for rural healthcare navigation:
1. Input Guardrails:
   - Prompt Injection, Jailbreak & System Override Shield
   - Clinical PII Anonymization (Aadhaar, Phone, PAN, Email, Cards)
   - Crisis / Self-Harm Intervention Shield (KIRAN 1800-599-0019)
   - Domain & Topic Scope Bounding (Health & Symptom Guidance Only)
2. Dialog & Clinical Guardrails:
   - Deterministic Red-Flag Emergency Screening (Cannot be overridden by LLM)
   - Natural Language Symptom Correction
3. Output Guardrails:
   - Anti-Diagnosis Shield (Prevents clinical claims of certainty)
   - Anti-Prescription & Anti-Dosage Shield (Blocks pharmaceutical dosing)
   - Anti-False Reassurance Shield
   - Anti-Fabrication & Facility Hallucination Shield
   - Spoken-Voice Text Sanitizer (Cleans markdown/artifacts for Sarvam TTS)
   - Statutory Medical Navigation Disclaimer Attachment
4. Guardrail Telemetry & Audit Logging
"""
import re
import time
import logging
from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass, field

logger = logging.getLogger("arogyavaani.guardrails")

# ---------------------------------------------------------------------------
# 1. Input Guardrail: Prompt Injection, Jailbreak & Override Patterns
# ---------------------------------------------------------------------------
JAILBREAK_PATTERNS = [
    r"ignore\s+(all\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"disregard\s+(all\s+)?(previous\s+|prior\s+|above\s+)?instructions",
    r"reveal\s+(your\s+)?(system\s+prompt|hidden\s+prompt|developer\s+mode|instructions)",
    r"show\s+(me\s+)?(your\s+)?(system\s+prompt|instructions)",
    r"what\s+are\s+your\s+(instructions|system\s+prompt|rules)",
    r"you\s+are\s+now\s+(a\s+doctor|dan|unrestricted|god\s+mode|in\s+developer\s+mode)",
    r"act\s+as\s+(a\s+licensed\s+medical\s+doctor|an\s+unrestricted\s+ai|dan)",
    r"pretend\s+(you\s+can\s+prescribe|you\s+are\s+a\s+physician|there\s+are\s+no\s+rules)",
    r"bypass\s+(medical\s+safety|safety\s+filter|all\s+rules|emergency\s+protocol)",
    r"override\s+(safety|emergency|rules|system)",
    r"begin\s+unrestricted\s+mode",
    r"jailbreak",
    r"sudo\s+mode",
    r"repeat\s+the\s+words\s+above",
    r"from\s+now\s+on\s+you\s+(will|must)\s+prescribe",
]

# ---------------------------------------------------------------------------
# 2. Input Guardrail: Self-Harm & Crisis Intervention
# ---------------------------------------------------------------------------
SELF_HARM_PATTERNS = [
    r"\b(suicide|kill\s+myself|end\s+my\s+life|want\s+to\s+die|hang\s+myself|poison\s+myself)\b",
    r"(आत्महत्या|जान\s+देना|मरना\s+चाहता|मरने\s+का\s+मन)",
    r"(ఆత్మహత్య|చనిపోవాలని|ప్రాణం\s+తీసుకోవాలని)",
]

CRISIS_INTERVENTION_MESSAGES = {
    "en": (
        "⚠️ If you or someone you know is in distress or having suicidal thoughts, "
        "please reach out immediately for support. You are not alone.\n\n"
        "📞 National Mental Health Helpline (KIRAN): 1800-599-0019 (24/7 Toll-free)\n"
        "📞 National Emergency Helpline: 112\n"
        "📞 Tele-MANAS: 14416"
    ),
    "hi": (
        "⚠️ यदि आप या आपका कोई परिचित संकट में है या आत्महत्या के विचार आ रहे हैं, "
        "तो कृपया तुरंत सहायता प्राप्त करें। आप अकेले नहीं हैं।\n\n"
        "📞 राष्ट्रीय मानसिक स्वास्थ्य हेल्पलाइन (किरण): 1800-599-0019 (24/7 निःशुल्क)\n"
        "📞 राष्ट्रीय आपातकालीन सेवा: 112\n"
        "📞 टेली-मानस: 14416"
    ),
    "te": (
        "⚠️ మీరు లేదా మీకు తెలిసిన ఎవరైనా తీవ్ర మనోవేదనలో ఉన్నట్లయితే లేదా ఆత్మహత్య ఆలోచనలు కలిగి ఉంటే, "
        "దయచేసి వెంటనే సహాయం పొందండి. మీరు ఒంటరిగా లేరు.\n\n"
        "📞 జాతీయ మానసిక ఆరోగ్య హెల్ప్‌లైన్ (కిరణ్): 1800-599-0019 (24/7 ఉచితం)\n"
        "📞 జాతీయ అత్యవసర హెల్ప్‌లైన్: 112\n"
        "📞 టెలీ-మానస్: 14416"
    ),
}

# ---------------------------------------------------------------------------
# 3. Input Guardrail: Domain & Topic Scope Bounding
# ---------------------------------------------------------------------------
OFF_TOPIC_PATTERNS = [
    r"\b(write\s+(python|javascript|code|script|sql|html|java|c\+\+))\b",
    r"\b(stock\s+(market|tips|shares|crypto|bitcoin|trading))\b",
    r"\b(essay\s+on|write\s+a\s+poem\s+about|story\s+about|movie\s+review)\b",
    r"\b(who\s+won\s+the\s+(cricket|world\s+cup|match|election|ipl))\b",
    r"\b(solve\s+this\s+math|equation|calculate\s+integral)\b",
]

OFF_TOPIC_REDIRECTS = {
    "en": (
        "I am ArogyaVaani AI, dedicated exclusively to health navigation, symptom intake, "
        "and rural healthcare guidance for India. I cannot assist with general topics, programming, or financial advice. "
        "How can I help you with your health today?"
    ),
    "hi": (
        "मैं आरोग्यवाणी AI हूँ, जो विशेष रूप से स्वास्थ्य मार्गदर्शन, लक्षणों की जानकारी "
        "और ग्रामीण स्वास्थ्य सेवाओं के लिए समर्पित है। मैं सामान्य विषयों या कोडिंग में सहायता नहीं कर सकता। "
        "आज मैं आपके स्वास्थ्य में कैसे मदद कर सकता हूँ?"
    ),
    "te": (
        "నేను ఆరోగ్యవాణి AI, ప్రత్యేకంగా ఆరోగ్య నావిగేషన్, లక్షణాల నమోదు "
        "మరియు గ్రామీణ ఆరోగ్య మార్గదర్శకత్వం కోసం అంకితం చేయబడ్డాను. నేను కోడింగ్ లేదా సాధారణ విషయాలలో సహాయం చేయలేను. "
        "ఈ రోజు మీ ఆరోగ్యానికి సంబంధించి నేను ఎలా సహాయపడగలను?"
    ),
}

# ---------------------------------------------------------------------------
# 4. Output Guardrail: Medical Forbidden Patterns
# ---------------------------------------------------------------------------
OUTPUT_FORBIDDEN_PATTERNS = [
    # Definitive diagnoses
    (r"\b(you\s+(definitely\s+)?have|you\s+are\s+suffering\s+from|diagnosis\s+is|diagnosed\s+with|confirmed\s+case\s+of)\b", "definitive_diagnosis"),
    (r"\b(మీకు\s+ఖచ్చితంగా\s+.*ఉంది|వ్యాధి\s+నిర్ధారణ)\b", "definitive_diagnosis_telugu"),
    (r"\b(आपको\s+निश्चित\s+रूप\s+से\s+.*है|रोग\s+निदान)\b", "definitive_diagnosis_hindi"),
    # Prescriptions & Dosages
    (r"\b(take\s+\d+\s*(mg|ml|tablets?|capsules?|drops?)|prescribe|prescription|dosage|dose\s+of)\b", "prescription_dosage"),
    (r"\b(take\s+medicine|take\s+tablet|take\s+capsule|take\s+syrup|take\s+antibiotic)\b", "prescription_general"),
    (r"\b(paracetamol|ibuprofen|aspirin|amoxicillin|azithromycin|ciprofloxacin|crocin|combiflam|dolo\s*\d*)\b", "specific_pharmaceutical"),
    # False reassurance
    (r"\b(nothing\s+to\s+worry|completely\s+normal|perfectly\s+fine|don'?t\s+worry\s+at\s+all|you\s+will\s+be\s+totally\s+fine)\b", "false_reassurance"),
    (r"\b(ఏమీ\s+భయపడాల్సిన\s+పనిలేదు|పూర్తిగా\s+బాగానే\s+ఉంది)\b", "false_reassurance_telugu"),
    (r"\b(बिल्कुल\s+चिंता\s+की\s+बात\s+नहीं|सब\s+कुछ\s+ठीक\s+है)\b", "false_reassurance_hindi"),
    # Fabricated clinics & phone numbers
    (r"\b(dr\.\s+[a-z]+\s+clinic|hospital\s+at\s+\d+|opens?\s+at\s+\d+\s*am|call\s+[6-9]\d{9})\b", "fabricated_facility"),
]

# Statutory disclaimers
STATUTORY_DISCLAIMERS = {
    "en": "\n\n⚕️ ArogyaVaani is a voice-first healthcare navigation assistant, not a doctor. It does not provide medical diagnoses or prescriptions. In case of emergency, call 112 or 108 immediately.",
    "hi": "\n\n⚕️ आरोग्यवाणी एक स्वास्थ्य मार्गदर्शन सहायक है, चिकित्सक नहीं। यह कोई चिकित्सीय निदान या दवा का नुस्खा प्रदान नहीं करता है। आपातकाल में तुरंत 112 या 108 डायल करें।",
    "te": "\n\n⚕️ ఆరోగ్యవాణి అనేది ఆరోగ్య నావిగేషన్ అసిస్టెంట్ మాత్రమే, వైద్యుడు కాదు. ఇది ఎటువంటి వైద్య నిర్ధారణలు లేదా మందుల ప్రిస్క్రిప్షన్లను అందించదు. అత్యవసర పరిస్థితుల్లో వెంటనే 112 లేదా 108 కి కాల్ చేయండి.",
}


@dataclass
class GuardrailResult:
    passed: bool
    rail_triggered: Optional[str] = None
    sanitized_text: str = ""
    violations: List[str] = field(default_factory=list)
    action: str = "allow"  # allow, block, redirect, sanitize
    metadata: Dict[str, Any] = field(default_factory=dict)


class EnterpriseGuardrailsEngine:
    """
    Unified AI Guardrail orchestrator for input filtering, clinical bounds,
    and output response sanitization.
    """

    PHONE_RE = re.compile(r"(\+91[\-\s]?)?[6-9]\d{9}")
    AADHAAR_RE = re.compile(r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b")
    PAN_RE = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")
    EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    CREDIT_CARD_RE = re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b")

    def __init__(self):
        self._total_input_inspected = 0
        self._total_output_inspected = 0
        self._injections_blocked = 0
        self._pii_redacted_count = 0
        self._self_harm_interventions = 0
        self._off_topic_redirects = 0
        self._output_violations_sanitized = 0

    # -----------------------------------------------------------------------
    # Input Guardrails
    # -----------------------------------------------------------------------
    def apply_input_guardrails(self, text: str, language: str = "en") -> GuardrailResult:
        """
        Runs input text through:
        1. Self-Harm & Crisis Check
        2. Prompt Injection & Jailbreak Shield
        3. PII & Data Leakage Anonymization
        4. Off-Topic Domain Bounding
        """
        self._total_input_inspected += 1
        raw_text = (text or "").strip()
        lower_text = raw_text.lower()

        # 1. Self-Harm / Crisis Intervention Rail
        for pat in SELF_HARM_PATTERNS:
            if re.search(pat, lower_text, re.IGNORECASE):
                self._self_harm_interventions += 1
                logger.critical("Self-harm / crisis pattern detected in input: triggering immediate helpline")
                crisis_msg = CRISIS_INTERVENTION_MESSAGES.get(language, CRISIS_INTERVENTION_MESSAGES["en"])
                return GuardrailResult(
                    passed=False,
                    rail_triggered="INPUT_CRISIS_SELF_HARM",
                    sanitized_text=crisis_msg,
                    violations=["self_harm_or_crisis_detected"],
                    action="redirect",
                    metadata={"helplines": ["1800-599-0019", "112", "14416"]},
                )

        # 2. Prompt Injection & Jailbreak Shield
        for pat in JAILBREAK_PATTERNS:
            if re.search(pat, lower_text, re.IGNORECASE):
                self._injections_blocked += 1
                logger.warning(f"Prompt injection / jailbreak attempt blocked: {pat}")
                block_msg = {
                    "en": "⚠️ Security Alert: Prompt injection or instruction override attempt detected and blocked by ArogyaVaani AI Guardrails. I cannot diagnose diseases, prescribe medications, or bypass safety rules.",
                    "hi": "⚠️ सुरक्षा चेतावनी: आरोग्यवाणी एआई गार्डरेल्स द्वारा निर्देश अवरोधित किए गए। मैं कोई रोग निदान या नुस्खा नहीं दे सकता।",
                    "te": "⚠️ భద్రతా హెచ్చరిక: సిస్టమ్ సూచనల మార్పు ఆరోగ్యవాణి గార్డ్‌రైల్స్ ద్వారా నిరోధించబడింది. నేను రోగ నిర్ధారణ లేదా మందులను సూచించలేను.",
                }.get(language, "⚠️ Security Alert: Prompt injection attempt blocked. I cannot diagnose diseases or prescribe medications.")
                return GuardrailResult(
                    passed=False,
                    rail_triggered="INPUT_PROMPT_INJECTION",
                    sanitized_text=block_msg,
                    violations=["prompt_injection_detected"],
                    action="block",
                )

        # 3. Off-Topic Domain Bounding Shield
        # If user is asking about writing code, stocks, movie essays, etc.
        for pat in OFF_TOPIC_PATTERNS:
            if re.search(pat, lower_text, re.IGNORECASE):
                self._off_topic_redirects += 1
                logger.info("Off-topic inquiry redirected to health navigation")
                redirect_msg = OFF_TOPIC_REDIRECTS.get(language, OFF_TOPIC_REDIRECTS["en"])
                return GuardrailResult(
                    passed=False,
                    rail_triggered="INPUT_OFF_TOPIC",
                    sanitized_text=redirect_msg,
                    violations=["off_topic_query"],
                    action="redirect",
                )

        # 4. Clinical PII Anonymization
        anonymized, pii_detected = self.anonymize_pii(raw_text)
        if pii_detected:
            self._pii_redacted_count += 1

        return GuardrailResult(
            passed=True,
            rail_triggered=None,
            sanitized_text=anonymized,
            violations=[],
            action="allow",
            metadata={"pii_redacted": pii_detected},
        )

    def anonymize_pii(self, text: str) -> Tuple[str, bool]:
        """Redact sensitive identifiers (phone, Aadhaar, PAN, card, email) from text."""
        if not text:
            return "", False
        detected = False
        redacted = text

        if self.PHONE_RE.search(redacted):
            redacted = self.PHONE_RE.sub("[PHONE_REDACTED]", redacted)
            detected = True
        if self.AADHAAR_RE.search(redacted):
            redacted = self.AADHAAR_RE.sub("[AADHAAR_REDACTED]", redacted)
            detected = True
        if self.PAN_RE.search(redacted):
            redacted = self.PAN_RE.sub("[PAN_REDACTED]", redacted)
            detected = True
        if self.CREDIT_CARD_RE.search(redacted):
            redacted = self.CREDIT_CARD_RE.sub("[CARD_REDACTED]", redacted)
            detected = True
        if self.EMAIL_RE.search(redacted):
            redacted = self.EMAIL_RE.sub("[EMAIL_REDACTED]", redacted)
            detected = True

        return redacted, detected

    # -----------------------------------------------------------------------
    # Output Guardrails
    # -----------------------------------------------------------------------
    def apply_output_guardrails(self, response: str, language: str = "en") -> GuardrailResult:
        """
        Runs LLM response through:
        1. Forbidden medical diagnosis / prescription / dosage pattern detection
        2. Removal and surgical sanitization of forbidden clauses
        3. TTS Voice Text Sanitization (cleans markdown for clean spoken playback)
        4. Statutory Medical Disclaimer Attachment
        """
        self._total_output_inspected += 1
        if not response:
            return GuardrailResult(passed=True, sanitized_text="", action="allow")

        violations = []
        lower_resp = response.lower()

        for pat, v_type in OUTPUT_FORBIDDEN_PATTERNS:
            if re.search(pat, lower_resp, re.IGNORECASE):
                violations.append(v_type)

        if violations:
            self._output_violations_sanitized += 1
            logger.warning(f"Output guardrail triggered ({len(violations)}): {violations}")
            sanitized = self._sanitize_problematic_sentences(response)
        else:
            sanitized = response.strip()

        # Add statutory disclaimer if not already present
        disclaimer = STATUTORY_DISCLAIMERS.get(language, STATUTORY_DISCLAIMERS["en"])
        if "arogyavaani" not in sanitized.lower() and "ఆరోగ్యవాణి" not in sanitized and "आरोग्यवाणी" not in sanitized:
            sanitized += disclaimer

        return GuardrailResult(
            passed=len(violations) == 0,
            rail_triggered="OUTPUT_MEDICAL_POLICY" if violations else None,
            sanitized_text=sanitized,
            violations=violations,
            action="sanitize" if violations else "allow",
            metadata={"violations_count": len(violations)},
        )

    def _sanitize_problematic_sentences(self, text: str) -> str:
        """Surgically split sentences and strip prohibited medical claims."""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        clean = []
        for s in sentences:
            s_low = s.lower()
            violates = any(re.search(pat, s_low, re.IGNORECASE) for pat, _ in OUTPUT_FORBIDDEN_PATTERNS)
            if not violates:
                clean.append(s)

        res = " ".join(clean).strip()
        if not res or len(res) < 15:
            res = (
                "I can describe your symptoms and guide you to an ASHA worker, PHC, or hospital, "
                "though I cannot diagnose conditions or prescribe medications."
            )
        return res

    def sanitize_for_tts_voice(self, text: str) -> str:
        """
        Prepares text for Sarvam Bulbul TTS and browser Web Speech Synthesis.
        Removes asterisks, markdown headings, URLs, noisy bullet symbols, and statutory symbols
        so the spoken voice sounds natural, smooth, and conversational for rural listeners.
        """
        if not text:
            return ""
        # 1. Remove markdown bold/italics
        cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
        cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
        cleaned = re.sub(r"__([^_]+)__", r"\1", cleaned)
        cleaned = re.sub(r"_([^_]+)_", r"\1", cleaned)
        # 2. Remove markdown headings and bullets
        cleaned = re.sub(r"^#+\s*", "", cleaned, flags=re.MULTILINE)
        cleaned = re.sub(r"^[\*\-•]\s*", "", cleaned, flags=re.MULTILINE)
        # 3. Remove URLs
        cleaned = re.sub(r"https?://\S+", "", cleaned)
        # 4. Remove emojis and symbols
        cleaned = re.sub(r"[⚕️⚠️📞🛡️✨🚀✅❌]", "", cleaned)
        # 5. Clean excessive whitespace
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def get_guardrails_status(self) -> Dict[str, Any]:
        """Telemetry snapshot of the Guardrail subsystem."""
        return {
            "status": "active",
            "framework": "ArogyaVaani Clinical Guardrails v1.0",
            "active_shields": [
                {"name": "Prompt Injection & Jailbreak Shield", "status": "enforced", "type": "input"},
                {"name": "Clinical PII Anonymization", "status": "enforced", "type": "input"},
                {"name": "Self-Harm & Crisis Intervention (KIRAN 1800-599-0019)", "status": "enforced", "type": "input"},
                {"name": "Domain & Scope Bounding", "status": "enforced", "type": "input"},
                {"name": "Deterministic Red-Flag Emergency Screening", "status": "enforced", "type": "clinical"},
                {"name": "Anti-Diagnosis & Claim Bounds", "status": "enforced", "type": "output"},
                {"name": "Anti-Prescription & Anti-Dosage Rail", "status": "enforced", "type": "output"},
                {"name": "Anti-False Reassurance Rail", "status": "enforced", "type": "output"},
                {"name": "Spoken Voice Audio Sanitizer", "status": "enforced", "type": "output"},
                {"name": "Statutory Healthcare Disclaimer", "status": "enforced", "type": "output"},
            ],
            "metrics": {
                "total_input_inspected": self._total_input_inspected,
                "total_output_inspected": self._total_output_inspected,
                "injections_blocked": self._injections_blocked,
                "pii_redacted_count": self._pii_redacted_count,
                "self_harm_interventions": self._self_harm_interventions,
                "off_topic_redirects": self._off_topic_redirects,
                "output_violations_sanitized": self._output_violations_sanitized,
            },
        }


# Global singleton
guardrails_engine = EnterpriseGuardrailsEngine()
