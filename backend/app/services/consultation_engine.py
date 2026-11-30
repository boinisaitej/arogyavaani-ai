"""
ArogyaVaani AI - Consultation Engine
Core deterministic consultation logic that works WITHOUT any API keys.
Handles state transitions, symptom extraction, clarification, ambiguous duration,
natural-language patient corrections, rural awareness content, and care navigation.
"""
import re
import logging
from typing import Optional, Dict, List, Tuple

from app.models.database import Consultation, ConsultationState, CareLevel

logger = logging.getLogger("arogyavaani.engine")

LANGUAGES = {
    "en": {"name": "English", "native": "English"},
    "hi": {"name": "Hindi", "native": "हिन्दी"},
    "te": {"name": "Telugu", "native": "తెలుగు"},
    "ta": {"name": "Tamil", "native": "தமிழ்"},
    "kn": {"name": "Kannada", "native": "ಕನ್ನಡ"},
}

RESPONSES = {
    ConsultationState.WELCOME: {
        "en": "Namaste! Welcome to ArogyaVaani. I can help you understand where to seek healthcare. I cannot diagnose illnesses or prescribe medicines. You can speak in English, Hindi, or Telugu. How can I help you today?",
        "te": "నమస్తే! ArogyaVaani కి స్వాగతం. మీకు ఆరోగ్య సంరక్షణ ఎక్కడ పొందాలో అర్థం చేసుకోవడంలో నేను సహాయపడగలను. నేను వ్యాధులను నిర్ధారించలేను లేదా మందులు ప్రిస్క్రైబ్ చేయలేను. మీరు తెలుగు, హిందీ లేదా ఆంగ్లంలో మాట్లాడవచ్చు.",
        "hi": "नमस्ते! ArogyaVaani में स्वागत है। मैं आपको यह समझने में मदद कर सकता हूं कि स्वास्थ्य सेवा कहां लेनी चाहिए। मैं बीमारियों का निदान नहीं कर सकता और न ही दवाइयां लिख सकता हूं।"
    },
    ConsultationState.CONSENT: {
        "en": "Before we begin, I will ask about your symptoms to guide you to the right healthcare. Your information is kept private. Do you agree to continue? (Say 'yes' or 'no')",
        "te": "మనం ప్రారంభించే ముందు: మీకు సరైన ఆరోగ్య సంరక్షణకు మార్గనిర్దేశం చేయడానికి నేను మీ లక్షణాల గురించి అడుగుతాను. కొనసాగించడానికి అంగీకరిస్తున్నారా? ('అవును' లేదా 'కాదు' చెప్పండి)",
        "hi": "शुरू करने से पहले: सही स्वास्थ्य सेवा की ओर मार्गदर्शन करने के लिए मैं आपके लक्षणों के बारे में पूछूंगा। क्या आप जारी रखने के लिए सहमत हैं? ('हां' या 'नहीं' कहें)"
    },
    ConsultationState.PATIENT_IDENTIFICATION: {
        "en": "Is this consultation for yourself or for a family member?",
        "te": "ఈ సంప్రదింపు మీ కోసమా, లేక మీ కుటుంబ సభ్యుల కోసమా?",
        "hi": "यह परामर्श आपके लिए है या किसी परिवार के सदस्य के लिए?"
    },
    "age_question": {
        "en": "Could you tell me the approximate age group? (child, adult, or elderly)",
        "te": "దయచేసి వయస్సు సమూహం చెప్పగలరా? (పిల్లలు, వయోజనులు, లేదా వృద్ధులు)",
        "hi": "कृपया अनुमानित आयु समूह बताएं? (बच्चा, वयस्क, या बुजुर्ग)"
    },
    ConsultationState.SYMPTOM_COLLECTION: {
        "en": "What health concern brings you here today? Please describe in your own words.",
        "te": "మీకు ఏమి ఇబ్బందిగా ఉంది? మీ మాటల్లో చెప్పండి.",
        "hi": "आज आपको क्या स्वास्थ्य समस्या है? कृपया अपने शब्दों में बताएं।"
    },
    ConsultationState.CONFIRMATION: {
        "en": "Let me confirm what I understood:\n{summary}\n\nDid I understand correctly?",
        "te": "నేను అర్థం చేసుకున్నది నిర్ధారించనివ్వండి:\n{summary}\n\nనేను సరిగ్గా అర్థం చేసుకున్నానా?",
        "hi": "मैंने जो समझा उसकी पुष्टि करता हूं:\n{summary}\n\nक्या मैंने सही समझा?"
    },
    ConsultationState.EMERGENCY_ESCALATION: {
        "en": "⚠️ EMERGENCY: Based on what you described, you may need immediate medical attention. Please call 112 or 108 ambulance or go to the nearest emergency hospital NOW.",
        "te": "⚠️ అత్యవసరం: మీరు వివరించిన దాని ఆధారంగా, మీకు తక్షణ వైద్య సహాయం అవసరం కావచ్చు. ఇప్పుడే 112 లేదా 108కి కాల్ చేయండి లేదా సమీపంలోని అత్యవసర ఆసుపత్రికి వెళ్ళండి.",
        "hi": "⚠️ आपातकाल: आपने जो बताया उसके आधार पर, आपको तुरंत चिकित्सा सहायता की आवश्यकता हो सकती है। अभी 112 या 108 पर कॉल करें या निकटतम आपातकालीन अस्पताल जाएं।"
    }
}

SYMPTOM_PATTERNS = {
    "headache": {
        "patterns": [r"\b(headache|head\s*ache|head\s+pain|head\s+hurts?|sir\s*dard)\b",
                     r"(thalanopp|తలనొప్పి|सिरदर्द|सिर\s*में\s*दर्द)"],
        "category": "neurological"
    },
    "fever": {
        "patterns": [r"\b(fever|temperature|bukhar|jwaram)\b", r"(జ్వరం|बुखार)"],
        "category": "general"
    },
    "dizziness": {
        "patterns": [r"\b(dizz|giddi|chakkar)\b", r"(kallu\s*tirug|కళ్ళు\s*తిరుగు|चक्कर)"],
        "category": "neurological"
    },
    "body_pain": {
        "patterns": [r"\b(body\s*pain|body\s+ache|shareer\s+dard|badan\s+dard)\b",
                     r"(శరీరం\s*నొప్పి|ఒళ్ళు\s*నొప్పులు|ollu\s*noppulu|शरीर\s*दर्द|बदन\s*दर्द)"],
        "category": "general"
    },
    "cough": {
        "patterns": [r"\b(cough|khansi|daggu)\b", r"(దగ్గు|खांसी)"],
        "category": "respiratory"
    },
    "cold": {
        "patterns": [r"\b(cold|runny\s+nose|sardi|jukam)\b", r"(జలుబు|सर्दी|जुकाम)"],
        "category": "respiratory"
    },
    "stomach_pain": {
        "patterns": [r"\b(stomach\s*pain|belly\s*ache|abdominal|pet\s*dard)\b",
                     r"(కడుపు\s*నొప్పి|kadupu\s*noppi|पेट\s*दर्द)"],
        "category": "gastrointestinal"
    },
    "vomiting": {
        "patterns": [r"\b(vomit|vomiting|throw\s+up|ulti|vanti)\b", r"(వాంతి|వాంతులు|उल्टी)"],
        "category": "gastrointestinal"
    },
    "diarrhea": {
        "patterns": [r"\b(diarr|loose\s+motion|dast)\b", r"(విరేచనాలు|दस्त)"],
        "category": "gastrointestinal"
    },
    "weakness": {
        "patterns": [r"\b(weak|weakness|tired|fatigue|kamzor|balaveenam|thakan)\b",
                     r"(బలహీనత|నీరసం|कमज़ोरी|थकान)"],
        "category": "general"
    },
    "breathing_difficulty": {
        "patterns": [r"\b(breath|suffoc|saans)\b", r"(శ్వాస|ఊపిరి|सांस)"],
        "category": "respiratory"
    },
    "chest_pain": {
        "patterns": [r"\b(chest\s*pain|chest\s+tight|seene?\s+dard)\b",
                     r"(ఛాతీ\s*నొప్పి|छाती\s*दर्द|सीने\s*दर्द)"],
        "category": "cardiovascular"
    },
    "skin_rash": {
        "patterns": [r"\b(rash|skin\s+itch|allergy|daane)\b", r"(చర్మం|దద్దుర్లు|दाने)"],
        "category": "dermatological"
    },
    "joint_pain": {
        "patterns": [r"\b(joint\s+pain|knee\s+pain|back\s+pain|kamar\s+dard)\b",
                     r"(మోకాలు\s*నొప్పి|కీళ్ళ\s*నొప్పి|जोड़ों\s*का\s*दर्द|कमर\s*दर्द)"],
        "category": "musculoskeletal"
    }
}

ONSET_PATTERNS = [
    (r"\b(yesterday\s+evening|kal\s+shaam|నిన్న\s*సాయంత్రం)\b", "yesterday evening"),
    (r"\b(this\s+morning|today\s+morning|aaj\s+subah|ee\s+rojey\s+morning)\b", "this morning"),
    (r"(ఈ\s*ఉదయం)", "this morning"),
    (r"\b(yesterday|kal)\b|(నిన్న)", "yesterday"),
    (r"\b(since\s+(\d+)\s+days?|for\s+(\d+)\s+days?|(\d+)\s+din\s+se)\b", "{} days ago"),
    (r"(\d+)\s*(రోజులు|రోజుల)", "{} days ago"),
    (r"\b(last\s+night|kal\s+raat|raat\s+se|raat\s+ko)\b|(రాత్రి)", "last night"),
    (r"\b(last\s+week|pichhle\s+hafte)\b|(గత\s*వారం)", "last week"),
    (r"\b(morning\s+nunchi|morning\s+se|since\s+morning)\b", "since morning"),
    (r"\b(saayantram\s+nunchi|evening\s+se|sham\s+se)\b", "since evening"),
]

DURATION_PATTERNS = [
    (r"\b(three\s+days|3\s+days)\b", "3 days"),
    (r"\b(two\s+days|2\s+days)\b", "2 days"),
    (r"\b(ten\s+days|10\s+days)\b", "10 days"),
    (r"\b(one\s+week|1\s+week|7\s+days)\b", "1 week"),
    (r"\b((\d+)\s*(hours?|hrs?|days?|weeks?))\b", "{}"),
]

# Ambiguous acoustic/homophone duration patterns (e.g. "to days" -> today vs 2 days vs 10 days)
AMBIGUOUS_DURATION_PATTERNS = [
    r"\bto\s+days?\b",
    r"\btwo\s+or\s+ten\b",
    r"\b2\s+or\s+10\b",
]

SEVERITY_PATTERNS = [
    (r"\b(very\s+bad|severe|extreme|unbearable|bahut\s+zyada|worst|terrible)\b", "severe"),
    (r"(చాలా\s*ఎక్కువ|తీవ్రం|భరించలేనంత|असहनीय)", "severe"),
    (r"\b(moderate|medium|thoda\s+zyada)\b|(మధ్యస్థం)", "moderate"),
    (r"\b(mild|light|slight|thoda|konchem)\b|(కొంచెం|తేలిక)", "mild"),
]

LANGUAGE_INDICATORS = {
    "te": [r"[\u0C00-\u0C7F]", r"\b(undi|unnayi|nunchi|chesanu|cheppandi|kosame|telugu\s+lo)\b"],
    "hi": [r"[\u0900-\u097F]", r"\b(hai|hain|mein|aur|kya|mujhe|bukhar|dard|hindi\s+mein)\b"],
    "en": [r"\b(the|is|are|was|have|has|my|your|what|how)\b"],
}

CLARIFICATION_TEMPLATES = {
    "onset": {
        "en": "When did the {symptom} start? Today, yesterday, or how many days ago?",
        "te": "{symptom} ఎప్పుడు మొదలైంది? ఈ రోజు, నిన్న, లేదా ఎన్ని రోజుల క్రితం?",
        "hi": "{symptom} कब शुरू हुआ? आज, कल, या कितने दिन पहले?"
    },
    "severity": {
        "en": "How severe is the {symptom}? Mild, moderate, or severe?",
        "te": "{symptom} ఎంత తీవ్రంగా ఉంది? తేలిక, మధ్యస్థం, లేదా తీవ్రం?",
        "hi": "{symptom} कितना गंभीर है? हल्का, मध्यम, या गंभीर?"
    },
    "duration": {
        "en": "How long has the {symptom} been going on?",
        "te": "{symptom} ఎంత కాలంగా ఉంది?",
        "hi": "{symptom} कितने समय से है?"
    },
    "ambiguous_duration": {
        "en": "I want to make sure I heard the timing right — did this start today, 2 days ago, or 10 days ago?",
        "te": "సమయం సరిగ్గా అర్థం చేసుకోవాలనుకుంటున్నాను — ఇది ఈ రోజు, 2 రోజుల క్రితం, లేదా 10 రోజుల క్రితం మొదలైందా?",
        "hi": "मैं समय की पुष्टि करना चाहता हूं — क्या यह आज, 2 दिन पहले, या 10 दिन पहले शुरू हुआ?"
    },
    "associated": {
        "en": "Do you have any other symptoms along with the {symptom}?",
        "te": "{symptom} తో పాటు ఇతర లక్షణాలు ఏమైనా ఉన్నాయా?",
        "hi": "{symptom} के साथ कोई और लक्षण भी हैं?"
    }
}

CARE_ROUTING_RULES = {
    "emergency": {
        "conditions": ["chest_pain", "breathing_difficulty", "unconsciousness", "seizure", "severe_bleeding", "poisoning", "snake_bite"],
        "care_level": CareLevel.EMERGENCY_HOSPITAL,
        "urgency": "immediate"
    },
    "urgent": {
        "conditions": ["high_fever_persistent", "severe_pain", "dehydration"],
        "care_level": CareLevel.URGENT_FACILITY,
        "urgency": "within_hours"
    },
    "specialist": {
        "conditions": ["chronic_condition", "recurring_severe"],
        "care_level": CareLevel.SPECIALIST,
        "urgency": "within_days"
    },
    "general": {
        "conditions": ["fever", "headache", "body_pain", "cough", "cold", "stomach_pain", "vomiting", "diarrhea"],
        "care_level": CareLevel.PRIMARY_HEALTHCARE,
        "urgency": "within_1_2_days"
    },
    "mild": {
        "conditions": ["mild_symptoms", "minor_concern", "weakness"],
        "care_level": CareLevel.ASHA_WORKER,
        "urgency": "when_convenient"
    }
}

HEALTH_AWARENESS_TOPICS = [
    {
        "id": "heat_stress",
        "title": {"en": "Heat Exhaustion & Sun Safety for Farmers", "te": "రైతులకు వడదెబ్బ నివారణ", "hi": "किसानों के लिए लू से बचाव"},
        "summary": {
            "en": "Drink water every 20 minutes in fields, rest in shade between 12 PM-3 PM, and watch for dizziness or hot dry skin.",
            "te": "పొలంలో పనిచేసేటప్పుడు ప్రతి 20 నిమిషాలకు నీరు త్రాగండి, మధ్యాహ్నం 12-3 గంటల మధ్య నీడలో విశ్రాంతి తీసుకోండి.",
            "hi": "खेत में काम करते समय हर 20 मिनट में पानी पिएं, दोपहर 12-3 बजे छाया में आराम करें और चक्कर आने पर ध्यान दें।"
        },
        "source": "WHO / National Health Mission India"
    },
    {
        "id": "hydration_ors",
        "title": {"en": "Safe Drinking Water & Dehydration Warning", "te": "సురక్షిత త్రాగునీరు & డీహైడ్రేషన్ జాగ్రత్తలు", "hi": "सुरक्षित पेयजल और निर्जलीकरण से बचाव"},
        "summary": {
            "en": "Use boiled or filtered water during monsoon/stomach illness. Seek PHC care quickly if a child has sunken eyes or cannot keep fluids down.",
            "te": "కడుపు నొప్పి లేదా విరేచనాలు ఉన్నప్పుడు కాచి చల్లార్చిన నీరు త్రాగండి. పిల్లలలో కళ్ళు లోతుగా పోవడం లేదా నీరు త్రాగలేకపోతే వెంటనే PHC కి వెళ్ళండి.",
            "hi": "दस्त या पेट दर्द में उबला पानी पिएं। यदि बच्चे की आंखें धंसी हों या पानी न पी सके, तो तुरंत PHC जाएं।"
        },
        "source": "MoHFW India / WHO"
    },
    {
        "id": "mosquito_fever",
        "title": {"en": "Monsoon Fever & Mosquito Prevention", "te": "వర్షాకాలపు జ్వరం & దోమల నివారణ", "hi": "मानसून बुखार और मच्छर से बचाव"},
        "summary": {
            "en": "Visit a PHC for blood testing if fever lasts more than 2-3 days or comes with chills, severe body pain, or rash. Drain stagnant water and sleep under nets.",
            "te": "జ్వరం 2-3 రోజులకు మించి ఉంటే లేదా చలి, తీవ్రమైన ఒళ్ళు నొప్పులు ఉంటే రక్త పరీక్ష కోసం PHC కి వెళ్ళండి. ఇంటి చుట్టూ నీరు నిల్వ ఉండకుండా చూడండి.",
            "hi": "यदि बुखार 2-3 दिन से अधिक रहे या ठंड लगना, तेज शरीर दर्द या दाने हों तो रक्त जांच के लिए PHC जाएं। मच्छरदानी का उपयोग करें।"
        },
        "source": "National Vector Borne Disease Control Programme (MoHFW)"
    },
    {
        "id": "maternal_child",
        "title": {"en": "Maternal & Infant Danger Signs", "te": "గర్భిణీలు & శిశువుల ప్రమాద సంకేతాలు", "hi": "मातृ एवं शिशु खतरे के संकेत"},
        "summary": {
            "en": "Contact ASHA/108 immediately for bleeding during pregnancy, severe swelling or blurred vision, or if a newborn breathes fast or refuses feeding.",
            "te": "గర్భధారణలో రక్తస్రావం, తీవ్రమైన తలనొప్పి/వాపు, లేదా శిశువు పాలు తాగకపోవడం/వేగంగా శ్వాస తీసుకోవడం కనిపిస్తే వెంటనే ASHA లేదా 108ని సంప్రదించండి.",
            "hi": "गर्भावस्था में रक्तस्राव, तेज सिरदर्द/सूजन, या नवजात में तेज सांस या दूध न पीने पर तुरंत आशा या 108 पर संपर्क करें।"
        },
        "source": "National Health Mission India"
    },
    {
        "id": "respiratory_tb",
        "title": {"en": "Persistent Cough & Lung Health", "te": "దీర్ఘకాలిక దగ్గు & ఊపిరితిత్తుల జాగ్రత్తలు", "hi": "लगातार खांसी और फेफड़ों की देखभाल"},
        "summary": {
            "en": "If a cough lasts 2 weeks or more, or includes weight loss, night sweats, or blood in sputum, visit your nearest PHC/CHC for free screening.",
            "te": "దగ్గు 2 వారాలు లేదా అంతకంటే ఎక్కువ కాలం ఉంటే, బరువు తగ్గడం లేదా రాత్రి చెమటలు ఉంటే ఉచిత పరీక్ష కోసం సమీపంలోని PHC/CHC కి వెళ్ళండి.",
            "hi": "यदि खांसी 2 सप्ताह या अधिक समय तक रहे, वजन घटे या रात में पसीना आए तो नजदीकी PHC/CHC में जांच कराएं।"
        },
        "source": "MoHFW India"
    },
    {
        "id": "asha_vs_phc",
        "title": {"en": "When to Contact ASHA, PHC, or 112 Emergency", "te": "ASHA, PHC, లేదా 112 ఎప్పుడు సంప్రదించాలి", "hi": "आशा, PHC या 112 आपातकाल कब चुनें"},
        "summary": {
            "en": "ASHA worker for maternal guidance & minor checks; PHC for persistent fever, cough or infections; 112/108 immediately for chest pain, breathing trouble, seizures, or snakebite.",
            "te": "చిన్న ఆరోగ్య సలహాలకు ASHA వర్కర్; జ్వరం లేదా దగ్గు కోసం PHC; ఛాతీ నొప్పి, శ్వాస ఇబ్బంది, పాము కాటుకు వెంటనే 112/108.",
            "hi": "सामान्य मार्गदर्शन के लिए आशा; लगातार बुखार/खांसी के लिए PHC; छाती दर्द, सांस की तकलीफ या सांप काटने पर तुरंत 112/108।"
        },
        "source": "National Health Mission India"
    }
]


class ConsultationEngine:
    """
    Deterministic consultation engine. Handles the full consultation flow
    WITHOUT any external API. This is the backbone for Demo Mode.
    """

    def detect_language(self, text: str) -> str:
        """Detect language from text."""
        lower = text.lower()
        if "telugu" in lower and ("speak" in lower or "matlad" in lower or "lo" in lower):
            return "te"
        if "hindi" in lower and ("speak" in lower or "baat" in lower or "mein" in lower):
            return "hi"
        for lang, patterns in LANGUAGE_INDICATORS.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    if lang != "en":
                        return lang
        return "en"

    def has_ambiguous_duration(self, text: str) -> bool:
        """Detect ambiguous spoken duration like 'to days' (today vs two days vs ten days)."""
        lower = text.lower()
        return any(re.search(pat, lower) for pat in AMBIGUOUS_DURATION_PATTERNS)

    def is_correction_message(self, text: str) -> bool:
        """Detect if user is correcting previously given symptom information."""
        lower = text.lower()
        correction_cues = [
            r"\b(actually|no,?\s+it\s+started|not\s+this\s+morning|correction|instead|wrong)\b",
            r"\b(change\s+onset|change\s+severity|correct\s+onset|correct\s+severity)\b",
            r"(కాదు|నిన్న\s*సాయంత్రం|తప్పు|సరిదిద్దండి)",
            r"(नहीं,\s*असली|कल\s*शाम|बदलें)",
        ]
        return any(re.search(pat, lower) for pat in correction_cues)

    def extract_symptoms(self, text: str) -> List[Dict]:
        """Extract symptoms from natural language text."""
        text_lower = text.lower()
        found_symptoms = []

        for symptom_name, symptom_data in SYMPTOM_PATTERNS.items():
            for pattern in symptom_data["patterns"]:
                if re.search(pattern, text_lower, re.IGNORECASE):
                    symptom = {
                        "name": symptom_name.replace("_", " "),
                        "original_expression": text,
                        "category": symptom_data["category"],
                        "onset": self._extract_onset(text_lower),
                        "severity": self._extract_severity(text_lower),
                        "duration": self._extract_duration(text_lower),
                        "confirmed": False
                    }
                    found_symptoms.append(symptom)
                    break

        return found_symptoms

    def _extract_onset(self, text: str) -> str:
        """Extract onset information from text."""
        for pattern, onset_template in ONSET_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if "{}" in onset_template:
                    groups = [g for g in match.groups() if g and g.isdigit()]
                    if groups:
                        return onset_template.format(groups[0])
                return onset_template
        return ""

    def _extract_duration(self, text: str) -> str:
        """Extract duration information from text."""
        if self.has_ambiguous_duration(text):
            return ""
        for pattern, template in DURATION_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                if "{}" in template:
                    return match.group(1)
                return template
        return ""

    def _extract_severity(self, text: str) -> str:
        """Extract severity from text."""
        for pattern, severity in SEVERITY_PATTERNS:
            if re.search(pattern, text, re.IGNORECASE):
                return severity
        return ""

    def get_next_clarification(self, symptoms: List[Dict], language: str = "en") -> Optional[str]:
        """Get the next clarification question based on missing info."""
        for symptom in symptoms:
            symptom_name = symptom.get("name", "symptom")
            if not symptom.get("onset"):
                template = CLARIFICATION_TEMPLATES["onset"].get(language, CLARIFICATION_TEMPLATES["onset"]["en"])
                return template.format(symptom=symptom_name)
            if not symptom.get("severity"):
                template = CLARIFICATION_TEMPLATES["severity"].get(language, CLARIFICATION_TEMPLATES["severity"]["en"])
                return template.format(symptom=symptom_name)
            if not symptom.get("duration"):
                template = CLARIFICATION_TEMPLATES["duration"].get(language, CLARIFICATION_TEMPLATES["duration"]["en"])
                return template.format(symptom=symptom_name)
        if symptoms and not any(s.get("associated_symptoms") for s in symptoms):
            main_symptom = symptoms[0].get("name", "symptom")
            template = CLARIFICATION_TEMPLATES["associated"].get(language, CLARIFICATION_TEMPLATES["associated"]["en"])
            return template.format(symptom=main_symptom)
        return None

    def determine_care_level(self, symptoms: List[Dict], is_emergency: bool) -> Tuple[str, str, str]:
        """Determine recommended care level, urgency, and reason."""
        if is_emergency:
            return (
                CareLevel.EMERGENCY_HOSPITAL.value,
                "immediate",
                "Emergency warning signs detected. Immediate medical attention is needed."
            )

        symptom_names = [s.get("name", "") for s in symptoms]
        severities = [s.get("severity", "") for s in symptoms]

        if "severe" in severities:
            return (
                CareLevel.URGENT_FACILITY.value,
                "within_hours",
                "Severe symptoms reported. Professional medical assessment recommended soon."
            )

        for symptom in symptom_names:
            for rule_name, rule in CARE_ROUTING_RULES.items():
                if symptom.replace(" ", "_") in rule["conditions"]:
                    return (
                        rule["care_level"].value,
                        rule["urgency"],
                        f"Based on reported {symptom}, {rule['care_level'].value.replace('_', ' ')} is recommended."
                    )

        return (
            CareLevel.PRIMARY_HEALTHCARE.value,
            "within_1_2_days",
            "Based on the reported symptoms, visiting a Primary Health Centre is recommended for professional assessment."
        )

    def build_summary(self, consultation: Consultation, symptoms: list, language: str = "en") -> str:
        """Build a patient-friendly summary."""
        parts = []

        if language == "te":
            parts.append("📋 సంప్రదింపు సారాంశం:")
            if consultation.patient_age_group:
                parts.append(f"వయస్సు సమూహం: {consultation.patient_age_group}")
            if symptoms:
                parts.append("\nనివేదించిన లక్షణాలు:")
                for s in symptoms:
                    line = f"  • {s.name}"
                    if s.onset: line += f" (మొదలు: {s.onset})"
                    if s.severity: line += f" (తీవ్రత: {s.severity})"
                    if s.duration: line += f" (వ్యవధి: {s.duration})"
                    if s.is_warning_sign: line += " ⚠️"
                    parts.append(line)
            if consultation.care_level:
                parts.append(f"\nసిఫార్సు చేసిన సంరక్షణ స్థాయి: {consultation.care_level.replace('_', ' ')}")
            parts.append("\n⚕️ ఇది వైద్య రోగ నిర్ధారణ కాదు. దయచేసి వైద్య నిపుణుడిని సంప్రదించండి.")
        elif language == "hi":
            parts.append("📋 परामर्श सारांश:")
            if consultation.patient_age_group:
                parts.append(f"आयु समूह: {consultation.patient_age_group}")
            if symptoms:
                parts.append("\nरिपोर्ट किए गए लक्षण:")
                for s in symptoms:
                    line = f"  • {s.name}"
                    if s.onset: line += f" (शुरुआत: {s.onset})"
                    if s.severity: line += f" (गंभीरता: {s.severity})"
                    if s.duration: line += f" (अवधि: {s.duration})"
                    if s.is_warning_sign: line += " ⚠️"
                    parts.append(line)
            if consultation.care_level:
                parts.append(f"\nअनुशंसित देखभाल स्तर: {consultation.care_level.replace('_', ' ')}")
            parts.append("\n⚕️ यह चिकित्सा निदान नहीं है। कृपया स्वास्थ्य पेशेवर से परामर्श करें।")
        else:
            parts.append("📋 Consultation Summary:")
            if consultation.patient_age_group:
                parts.append(f"Age Group: {consultation.patient_age_group}")
            if symptoms:
                parts.append("\nReported Symptoms:")
                for s in symptoms:
                    line = f"  • {s.name.title()}"
                    if s.onset: line += f" (onset: {s.onset})"
                    if s.severity: line += f" (severity: {s.severity})"
                    if s.duration: line += f" (duration: {s.duration})"
                    if s.is_warning_sign: line += " ⚠️"
                    parts.append(line)
            if consultation.care_level:
                label = consultation.care_level.replace("_", " ").title()
                parts.append(f"\nRecommended Care Level: {label}")
            if consultation.care_urgency:
                parts.append(f"Urgency: {consultation.care_urgency.replace('_', ' ')}")
            if consultation.care_reason:
                parts.append(f"Reason: {consultation.care_reason}")
            parts.append("\n⚕️ This is NOT a medical diagnosis. Please consult a qualified healthcare professional.")

        return "\n".join(parts)

    def process_consent_response(self, text: str) -> bool:
        """Check if user consented."""
        text_lower = text.lower().strip()
        if any(neg in text_lower for neg in ["no,", "no ", "don't", "do not", "disagree", "కదు", "కాదు", "नहीं"]) and text_lower.startswith("no"):
            return False
        positive = ["yes", "ok", "okay", "sure", "agree", "haan", "ha", "ji",
                     "avunu", "అవును", "हां", "हाँ", "correct", "accept"]
        return any(word in text_lower for word in positive)

    def process_patient_id(self, text: str) -> Tuple[str, bool]:
        """Determine patient relationship. Returns (relationship, need_age)."""
        text_lower = text.lower().strip()

        family_indicators = ["family", "child", "mother", "father", "son", "daughter",
                           "wife", "husband", "parent", "bache", "maa", "pitaji",
                           "కుటుంబం", "పిల్లల", "అమ్మ", "నాన్న"]
        for indicator in family_indicators:
            if indicator in text_lower:
                return "family_member", True

        self_indicators = ["myself", "me", "self", "i am",
                          "apne", "mera", "main", "khud",
                          "naa kosame", "na kosam", "నా కోసం", "nenu"]
        for indicator in self_indicators:
            if indicator in text_lower:
                return "self", True

        return "self", True

    def process_age_response(self, text: str) -> str:
        """Extract age group from response."""
        text_lower = text.lower().strip()

        numbers = re.findall(r'\d+', text)
        if numbers:
            age = int(numbers[0])
            if age < 18: return "child"
            elif age >= 60: return "elderly"
            else: return "adult"

        if any(w in text_lower for w in ["child", "kid", "baby", "bacha", "పిల్ల", "बच्चा"]):
            return "child"
        if any(w in text_lower for w in ["elder", "old", "senior", "buzurg", "వృద్ధ", "बुजुर्ग"]):
            return "elderly"

        return "adult"

    def get_navigation_details(self, care_level: str, language: str = "en") -> Dict:
        """Get detailed navigation info for a care level."""
        nav_info = {
            CareLevel.ASHA_WORKER.value: {
                "en": {
                    "label": "ASHA Worker",
                    "description": "Contact your local ASHA (Accredited Social Health Activist) worker. They can provide basic health guidance and help arrange further care if needed.",
                    "urgency": "When convenient",
                    "next_steps": ["Ask neighbors for local ASHA worker contact", "Visit during their available hours", "Bring any previous medical records"]
                },
                "te": {
                    "label": "ASHA వర్కర్",
                    "description": "మీ స్థానిక ASHA వర్కర్ ను సంప్రదించండి. వారు ప్రాథమిక ఆరోగ్య మార్గదర్శకత్వం అందించగలరు.",
                    "urgency": "అనుకూలమైనప్పుడు",
                    "next_steps": ["పొరుగువారిని ASHA వర్కర్ కాంటాక్ట్ కోసం అడగండి", "వారి అందుబాటు సమయంలో సందర్శించండి"]
                },
                "hi": {
                    "label": "आशा कार्यकर्ता",
                    "description": "अपनी स्थानीय आशा कार्यकर्ता से संपर्क करें।",
                    "urgency": "सुविधानुसार",
                    "next_steps": ["पड़ोसियों से आशा कार्यकर्ता का संपर्क पूछें"]
                }
            },
            CareLevel.PRIMARY_HEALTHCARE.value: {
                "en": {
                    "label": "Primary Health Centre (PHC)",
                    "description": "Visit your nearest Primary Health Centre. They provide outpatient care, basic lab tests, and can refer you to a specialist if needed.",
                    "urgency": "Within 1-2 days",
                    "next_steps": ["Visit nearest PHC during working hours", "Carry any previous prescriptions", "Describe your symptoms to the doctor"]
                },
                "te": {
                    "label": "ప్రాథమిక ఆరోగ్య కేంద్రం (PHC)",
                    "description": "మీ సమీపంలోని ప్రాథమిక ఆరోగ్య కేంద్రాన్ని సందర్శండి.",
                    "urgency": "1-2 రోజుల్లో",
                    "next_steps": ["పని గంటల్లో సమీపంలోని PHC ని సందర్శించండి", "మునుపటి ప్రిస్క్రిప్షన్లు తీసుకెళ్ళండి"]
                },
                "hi": {
                    "label": "प्राथमिक स्वास्थ्य केंद्र (PHC)",
                    "description": "अपने निकटतम प्राथमिक स्वास्थ्य केंद्र पर जाएं।",
                    "urgency": "1-2 दिनों में",
                    "next_steps": ["कार्य समय में निकटतम PHC पर जाएं", "पिछले नुस्खे साथ ले जाएं"]
                }
            },
            CareLevel.GENERAL_PHYSICIAN.value: {
                "en": {
                    "label": "General Physician",
                    "description": "Consult a qualified MBBS General Physician at your PHC or nearby clinic for thorough physical evaluation.",
                    "urgency": "Within 1-2 days",
                    "next_steps": ["Share your ArogyaVaani PDF symptom summary", "Mention onset, severity, and any past conditions"]
                },
                "te": {
                    "label": "సాధారణ వైద్యుడు (General Physician)",
                    "description": "సమగ్ర పరీక్ష కోసం PHC లేదా సమీప క్లినిక్‌లో అర్హత కలిగిన వైద్యుడిని సంప్రదించండి.",
                    "urgency": "1-2 రోజుల్లో",
                    "next_steps": ["మీ లక్షణాల సారాంశాన్ని వైద్యుడికి చూపించండి"]
                },
                "hi": {
                    "label": "सामान्य चिकित्सक (General Physician)",
                    "description": "विस्तृत जांच के लिए PHC या नजदीकी क्लिनिक में योग्य डॉक्टर से मिलें।",
                    "urgency": "1-2 दिनों में",
                    "next_steps": ["डॉक्टर को अपना लक्षण सारांश दिखाएं"]
                }
            },
            CareLevel.SPECIALIST.value: {
                "en": {
                    "label": "Specialist Doctor (CHC / District Hospital)",
                    "description": "Visit a Community Health Centre (CHC) or District Hospital for specialist evaluation if symptoms persist or recur.",
                    "urgency": "Within a few days",
                    "next_steps": ["Obtain referral from PHC if needed", "Carry previous lab reports and symptom summary"]
                },
                "te": {
                    "label": "నిపుణుల వైద్యుడు (CHC / జిల్లా ఆసుపత్రి)",
                    "description": "లక్షణాలు కొనసాగితే నిపుణుల పరీక్ష కోసం CHC లేదా జిల్లా ఆసుపత్రికి వెళ్ళండి.",
                    "urgency": "కొన్ని రోజుల్లో",
                    "next_steps": ["మునుపటి రిపోర్టులు మరియు సారాంశం తీసుకెళ్ళండి"]
                },
                "hi": {
                    "label": "विशेषज्ञ डॉक्टर (CHC / जिला अस्पताल)",
                    "description": "लक्षण बने रहने पर विशेषज्ञ जांच के लिए CHC या जिला अस्पताल जाएं।",
                    "urgency": "कुछ दिनों में",
                    "next_steps": ["पिछली जांच रिपोर्ट और सारांश साथ ले जाएं"]
                }
            },
            CareLevel.URGENT_FACILITY.value: {
                "en": {
                    "label": "Urgent Healthcare Facility / CHC",
                    "description": "Visit a Community Health Centre (CHC) or urgent clinic today for prompt clinical examination.",
                    "urgency": "Within hours",
                    "next_steps": ["Arrange transport to nearest CHC / hospital", "Do not ignore worsening symptoms", "Keep someone with you while travelling"]
                },
                "te": {
                    "label": "అత్యవసర క్లినిక్ / CHC",
                    "description": "త్వరిత వైద్య పరీక్ష కోసం ఈ రోజే సమీపంలోని CHC లేదా ఆసుపత్రికి వెళ్ళండి.",
                    "urgency": "కొన్ని గంటల్లో",
                    "next_steps": ["సమీపంలోని CHC కి వెళ్ళండి", "తోడుగా ఒకరిని తీసుకెళ్ళండి"]
                },
                "hi": {
                    "label": "तत्काल स्वास्थ्य केंद्र / CHC",
                    "description": "तुरंत जांच के लिए आज ही नजदीकी सामुदायिक स्वास्थ्य केंद्र (CHC) जाएं।",
                    "urgency": "कुछ घंटों में",
                    "next_steps": ["नजदीकी CHC जाएं", "लक्षण बढ़ने पर 108/112 कॉल करें"]
                }
            },
            CareLevel.EMERGENCY_HOSPITAL.value: {
                "en": {
                    "label": "Emergency Hospital",
                    "description": "Go to the nearest emergency hospital IMMEDIATELY or call 112.",
                    "urgency": "IMMEDIATE",
                    "next_steps": ["Call 112 for emergency ambulance", "Go to nearest district hospital emergency", "Do NOT wait", "Call 108 ambulance service"]
                },
                "te": {
                    "label": "అత్యవసర ఆసుపత్రి",
                    "description": "వెంటనే సమీపంలోని అత్యవసర ఆసుపత్రికి వెళ్ళండి లేదా 112కి కాల్ చేయండి.",
                    "urgency": "తక్షణం",
                    "next_steps": ["112కి కాల్ చేయండి", "సమీపంలోని జిల్లా ఆసుపత్రి ఎమర్జెన్సీకి వెళ్ళండి", "వేచి ఉండకండి"]
                },
                "hi": {
                    "label": "आपातकालीन अस्पताल",
                    "description": "तुरंत निकटतम आपातकालीन अस्पताल जाएं या 112 पर कॉल करें।",
                    "urgency": "तुरंत",
                    "next_steps": ["112 पर कॉल करें", "निकटतम जिला अस्पताल आपातकालीन विभाग जाएं", "इंतजार न करें"]
                }
            }
        }

        level_info = nav_info.get(care_level, nav_info.get(CareLevel.PRIMARY_HEALTHCARE.value))
        return level_info.get(language, level_info.get("en", {}))


consultation_engine = ConsultationEngine()
