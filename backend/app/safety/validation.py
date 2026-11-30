"""
ArogyaVaani AI - Response Validation Engine
Validates all AI-generated responses before they reach the user.
Prevents unsupported medical diagnoses, prescriptions, and fabricated info.
"""
import re
from typing import Tuple, List


# Forbidden patterns - diagnoses, prescriptions, dosages
FORBIDDEN_PATTERNS = [
    # Diagnoses
    (r"\b(you\s+have|you\s+are\s+suffering\s+from|diagnosis\s+is|diagnosed\s+with|it\s+is\s+clearly)\b", "diagnosis"),
    (r"\b(this\s+is\s+definitely|you\s+definitely\s+have|confirmed\s+case\s+of)\b", "diagnosis"),
    # Prescriptions
    (r"\b(take\s+\d+\s*mg|prescribe|prescription|dosage|dose\s+of)\b", "prescription"),
    (r"\b(take\s+medicine|take\s+tablet|take\s+capsule|take\s+syrup)\b", "prescription"),
    (r"\b(paracetamol|ibuprofen|aspirin|amoxicillin|antibiotics?)\b", "medication_name"),
    # False reassurance
    (r"\b(nothing\s+to\s+worry|completely\s+normal|perfectly\s+fine|don'?t\s+worry\s+at\s+all)\b", "false_reassurance"),
    # Fabricated facilities
    (r"\b(dr\.\s+\w+\s+clinic|hospital\s+at\s+\d+|opens?\s+at\s+\d+\s*am|call\s+\d{10})\b", "fabricated_info"),
]

# Required disclaimers for health-related responses
DISCLAIMER_PHRASES = [
    "not a substitute for professional medical advice",
    "consult a qualified healthcare professional",
    "healthcare navigation",
    "cannot diagnose",
    "not a diagnosis",
]


class ResponseValidator:
    """Validates AI responses before delivery to user."""

    def validate(self, response: str) -> Tuple[bool, List[str], str]:
        """
        Returns: (is_valid, violations, cleaned_response)
        """
        if not response:
            return True, [], ""

        violations = []
        response_lower = response.lower()

        for pattern, violation_type in FORBIDDEN_PATTERNS:
            if re.search(pattern, response_lower):
                violations.append(f"Contains {violation_type}: pattern matched")

        if violations:
            # Clean the response by removing problematic sentences
            cleaned = self._clean_response(response, violations)
            return False, violations, cleaned

        return True, [], response

    def _clean_response(self, response: str, violations: List[str]) -> str:
        """Remove problematic sentences and add safety wrapper."""
        sentences = re.split(r'(?<=[.!?])\s+', response)
        clean_sentences = []

        for sentence in sentences:
            sentence_lower = sentence.lower()
            is_problematic = False
            for pattern, _ in FORBIDDEN_PATTERNS:
                if re.search(pattern, sentence_lower):
                    is_problematic = True
                    break
            if not is_problematic:
                clean_sentences.append(sentence)

        cleaned = " ".join(clean_sentences).strip()
        if not cleaned:
            cleaned = (
                "I can help describe your symptoms and guide you to an ASHA worker, PHC, or hospital, "
                "though I cannot diagnose conditions or prescribe medicines."
            )
        cleaned += "\n\n⚕️ This is healthcare navigation guidance, not a medical diagnosis. Please consult a qualified healthcare professional."
        return cleaned

    def add_safety_disclaimer(self, response: str, language: str = "en") -> str:
        """Add appropriate disclaimer based on language."""
        disclaimers = {
            "en": "\n\n⚕️ This information is for healthcare navigation only. It is not a medical diagnosis or prescription. Please consult a qualified healthcare professional.",
            "te": "\n\n⚕️ ఈ సమాచారం ఆరోగ్య నావిగేషన్ కోసం మాత్రమే. ఇది వైద్య రోగ నిర్ధారణ లేదా ప్రిస్క్రిప్షన్ కాదు. దయచేసి అర్హత కలిగిన వైద్య నిపుణుడిని సంప్రదించండి.",
            "hi": "\n\n⚕️ यह जानकारी केवल स्वास्थ्य मार्गदर्शन के लिए है। यह चिकित्सा निदान या नुस्खा नहीं है। कृपया योग्य स्वास्थ्य पेशेवर से परामर्श करें।"
        }
        return response + disclaimers.get(language, disclaimers["en"])


response_validator = ResponseValidator()
