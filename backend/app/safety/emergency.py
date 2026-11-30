"""
ArogyaVaani AI - Emergency Safety Engine
Deterministic safety rules that NEVER depend on LLM.
Emergency detection works even when all APIs are down.
"""
import re
from typing import List
from dataclasses import dataclass


@dataclass
class SafetyResult:
    is_emergency: bool
    triggered_rules: List[str]
    confidence: float  # 0.0 to 1.0
    recommendation: str
    warning_signs: List[str]


# Emergency keywords in English, Hindi, Telugu (including rural expressions)
EMERGENCY_PATTERNS = {
    "breathing_difficulty": {
        "patterns": [
            r"\b(can'?t\s+breathe|cannot\s+breathe|difficulty\s+breathing|breathing\s+problem|breathless|suffocating|gasping)\b",
            r"\b(saans|sans)\s+(nahi|nahin|nhi)\s+(aa|a)\s+(rahi|raha)\b",
            r"\b(saans\s+lene\s+mein\s+taklif|saans\s+phool|dum\s+ghut)\b",
            r"(సాన్స్\s*नहीं|सांस\s*लेने\s*में\s*कठिनाई|सांस\s*फूल|दम\s*घुट)",
            r"(ఊపిరి\s*రావడం\s*లేదు|శ్వాస\s*ఇబ్బంది|ఊపిరి\s*ఆడట్లేదు)",
        ],
        "severity": "critical",
        "message_en": "Breathing difficulty detected. This may be an emergency.",
        "message_te": "శ్వాస ఇబ్బంది గుర్తించబడింది. ఇది అత్యవసర పరిస్థితి కావచ్చు.",
        "message_hi": "सांस लेने में कठिनाई पाई गई। यह आपातकालीन स्थिति हो सकती है।"
    },
    "chest_pain": {
        "patterns": [
            r"\b(chest\s+pain|heart\s+attack|chest\s+tight|chest\s+pressure|pain\s+in\s+chest)\b",
            r"(seene?\s*mein?\s*dard|chhati\s*mein?\s*dard|dil\s+ka\s+dora|छाती\s*में\s*दर्द|सीने\s*में\s*दर्द)",
            r"(ఛాతీ\s*నొప్పి|గుండె\s*నొప్పి|ఛాతిలో\s*నొప్పి|gunde\s*noppi)",
        ],
        "severity": "critical",
        "message_en": "Chest pain detected. Please seek emergency care immediately.",
        "message_te": "ఛాతీ నొప్పి గుర్తించబడింది. వెంటనే అత్యవసర వైద్యం పొందండి.",
        "message_hi": "छाती में दर्द पाया गया। कृपया तुरंत आपातकालीन देखभाल लें।"
    },
    "unconsciousness": {
        "patterns": [
            r"\b(unconscious|not\s+responding|passed\s+out|fainted|collapsed|unresponsive)\b",
            r"\b(behosh|hosh\s+nahi|behoshi|gir\s+gaya|gir\s+gayi)\b",
            r"(बेहोश|होश\s*नहीं)",
            r"(స్పృహ\s*లేదు|స్పృహ\s*కోల్పోయారు|పడిపోయారు|spruha\s*ledu)",
        ],
        "severity": "critical",
        "message_en": "Unconsciousness reported. This is an emergency.",
        "message_te": "స్పృహ లేదు. ఇది అత్యవసర పరిస్థితి.",
        "message_hi": "बेहोशी की सूचना। यह आपातकालीन स्थिति है।"
    },
    "seizure": {
        "patterns": [
            r"\b(seizure|seizures|convulsion|convulsions|fits|fitting|epilepsy\s+attack)\b",
            r"\b(mirgi|daura|jhatka|jhatke)\b",
            r"(మూర్ఛ|ఫిట్స్|మిర్గీ|मिर्गी|दौरे)",
        ],
        "severity": "critical",
        "message_en": "Seizure reported. Seek emergency medical help.",
        "message_te": "మూర్ఛ నివేదించబడింది. అత్యవసర వైద్య సహాయం పొందండి.",
        "message_hi": "दौरे की सूचना। आपातकालीन चिकित्सा सहायता लें।"
    },
    "severe_bleeding": {
        "patterns": [
            r"\b(severe\s+bleeding|heavy\s+bleeding|blood\s+won'?t\s+stop|bleeding\s+a\s+lot|profuse\s+bleeding|coughing\s+blood)\b",
            r"\b(bahut\s+khoon|khoon\s+band\s+nahi|khoon\s+nikal\s+raha)\b",
            r"(बहुत\s*खून|खून\s*बंद\s*नहीं)",
            r"(రక్తస్రావం\s*ఆగట్లేదు|చాలా\s*రక్తం|రక్తం\s*ఆగడం\s*లేదు)",
        ],
        "severity": "critical",
        "message_en": "Severe bleeding reported. Apply clean cloth pressure and seek emergency help.",
        "message_te": "తీవ్రమైన రక్తస్రావం. శుభ్రమైన గుడ్డతో ఒత్తిడి ఉంచి అత్యవసర సహాయం పొందండి.",
        "message_hi": "गंभीर रक्तस्राव की सूचना। साफ कपड़े से दबाव डालें और आपातकालीन सहायता लें।"
    },
    "stroke_signs": {
        "patterns": [
            r"\b(sudden\s+weakness|face\s+drooping|slurred\s+speech|can'?t\s+move\s+arm|one\s+side\s+weak|paralysis)\b",
            r"\b(ek\s+taraf\s+kamzori|muh\s+teda|bolne\s+mein\s+dikkat|lakwa)\b",
            r"(ఒక\s*వైపు\s*బలహీనత|మాట\s*రావడం\s*లేదు|ముఖం\s*వంకర|పక్షవాతం)",
        ],
        "severity": "critical",
        "message_en": "Possible stroke signs detected. Time is critical - call 112 now.",
        "message_te": "స్ట్రోక్ సంకేతాలు. సమయం చాలా ముఖ్యం - ఇప్పుడే 112కి కాల్ చేయండి.",
        "message_hi": "संभावित स्ट्रोक के संकेत। समय बहुत महत्वपूर्ण है - अभी 112 पर कॉल करें।"
    },
    "poisoning": {
        "patterns": [
            r"\b(poison|poisoning|drank\s+pesticide|drank\s+acid|swallowed\s+chemicals?)\b",
            r"\b(zehar|vish|keetnashak|dawai\s+pi\s+li)\b",
            r"(ज़हर|कीटनाशक)",
            r"(విషం|పురుగు\s*మందు\s*తాగారు|purugu\s*mandu)",
        ],
        "severity": "critical",
        "message_en": "Possible poisoning. Do NOT induce vomiting. Call 112 immediately.",
        "message_te": "విషం తీసుకున్నట్లు అనుమానం. వాంతి చేయించవద్దు. వెంటనే 112కి కాల్ చేయండి.",
        "message_hi": "संभावित विषाक्तता। उल्टी न कराएं। तुरंत 112 पर कॉल करें।"
    },
    "snake_bite": {
        "patterns": [
            r"\b(snake\s+bit|snake\s+bite|bitten\s+by\s+snake|scorpion\s+sting)\b",
            r"\b(saanp\s+ne\s+kata|saamp\s+kata|bichhu)\b",
            r"(सांप\s*ने\s*काटा|सांप\s*काट)",
            r"(పాము\s*కాటు|పాము\s*కరిచింది|paamu\s*katu)",
        ],
        "severity": "critical",
        "message_en": "Snake/venomous bite reported. Keep the limb still and get to hospital immediately.",
        "message_te": "పాము కాటు. కదలకుండా ఉండి వెంటనే ఆసుపత్రికి వెళ్ళండి.",
        "message_hi": "सांप के काटने की सूचना। अंग को स्थिर रखें और तुरंत अस्पताल जाएं।"
    },
    "maternal_pediatric_emergency": {
        "patterns": [
            r"\b(pregnancy\s+bleeding|bleeding\s+while\s+pregnant|baby\s+not\s+moving|child\s+not\s+waking|severe\s+dehydration)\b",
            r"\b(garbhavastha\s+mein\s+khoon|bacha\s+hil\s+nahi\s+raha)\b",
            r"(గర్భధారణలో\s*రక్తస్రావం|పిల్లవాడు\s*మేల్కొనడం\s*లేదు)",
        ],
        "severity": "critical",
        "message_en": "Urgent maternal/pediatric danger sign detected. Call 108/112 immediately.",
        "message_te": "తల్లి లేదా శిశువుకు అత్యవసర ప్రమాద సంకేతం గుర్తించబడింది. వెంటనే 108/112కి కాల్ చేయండి.",
        "message_hi": "मातृ या शिशु आपातकालीन संकेत पाया गया। तुरंत 108/112 पर कॉल करें।"
    },
}

# Negation patterns that indicate an emergency symptom is explicitly denied or historical
# NOTE: Avoid bare Telugu "లేదు" because phrases like "స్పృహ లేదు" (unconscious) mean ABSENT consciousness (an emergency!).
NEGATION_PATTERNS = [
    r"\b(don'?t\s+have|doesn'?t\s+have|haven'?t|hasn'?t|never\s+had|no\s+chest|no\s+pain|no\s+bleeding|no\s+seizure|without)\b",
    r"\b(dard\s+nahi\s+hai|nahin\s+hai|nhi\s+hai|bina)\b",
    r"(ఛాతీ\s*నొప్పి\s*లేదు|నొప్పి\s*లేదు|రక్తస్రావం\s*లేదు|మూర్ఛ\s*లేదు|కాదు|అవ్వలేదు)",
    r"\b(used\s+to|previously|in\s+the\s+past|earlier|last\s+year|years?\s+ago)\b",
    r"\b(pehle|pahle|pichhle)\b",
    r"(గతంలో|ఇంతకు\s*ముందు)",
]

# "Someone else" patterns - reduce priority only when clearly anecdotal/unrelated
THIRD_PERSON_PATTERNS = [
    r"\b(my\s+friend|my\s+neighbor|someone\s+i\s+know|heard\s+about|they\s+had)\b",
    r"\b(mere\s+dost|padosi|kisi\s+ko)\b",
    r"(నా\s*స్నేహితుడు|పొరుగు\s*వారు)",
]


class EmergencySafetyEngine:
    """
    Deterministic safety engine. All rules are hard-coded.
    LLM can NEVER downgrade an emergency detected by this engine.
    """

    def evaluate(self, text: str, language: str = "en") -> SafetyResult:
        """Evaluate text for emergency warning signs."""
        if not text or not text.strip():
            return SafetyResult(
                is_emergency=False,
                triggered_rules=[],
                confidence=0.0,
                recommendation="",
                warning_signs=[]
            )

        text_lower = text.lower().strip()
        triggered = []
        warning_signs = []

        has_negation = any(re.search(pat, text_lower) for pat in NEGATION_PATTERNS)
        is_third_person = any(re.search(pat, text_lower) for pat in THIRD_PERSON_PATTERNS)

        for rule_name, rule_data in EMERGENCY_PATTERNS.items():
            for pattern in rule_data["patterns"]:
                if re.search(pattern, text_lower):
                    triggered.append(rule_name)
                    warning_signs.append(rule_data.get(f"message_{language}", rule_data["message_en"]))
                    break

        if not triggered:
            return SafetyResult(
                is_emergency=False,
                triggered_rules=[],
                confidence=0.0,
                recommendation="",
                warning_signs=[]
            )

        confidence = 1.0
        if has_negation:
            confidence = 0.3
        if is_third_person:
            confidence *= 0.7

        is_emergency = confidence >= 0.5

        if is_emergency:
            if language == "te":
                recommendation = "⚠️ అత్యవసరం: వెంటనే 112 లేదా 108కి కాల్ చేయండి లేదా సమీపంలోని అత్యవసర ఆసుపత్రికి వెళ్ళండి."
            elif language == "hi":
                recommendation = "⚠️ आपातकाल: तुरंत 112 या 108 पर कॉल करें या निकटतम आपातकालीन अस्पताल जाएं।"
            else:
                recommendation = "⚠️ EMERGENCY: Call 112 (or 108 Ambulance) immediately or go to the nearest emergency hospital."
        else:
            if language == "te":
                recommendation = "మీరు అత్యవసర లక్షణాలను ప్రస్తావించారు కానీ అవి ఇప్పుడు లేవని చెప్పారు. అయినప్పటికీ, ఏవైనా ఆందోళనలు ఉంటే వైద్యుడిని సంప్రదించండి."
            elif language == "hi":
                recommendation = "आपने आपातकालीन लक्षणों का उल्लेख किया लेकिन बताया कि वे अभी नहीं हैं। फिर भी, किसी भी चिंता के लिए डॉक्टर से संपर्क करें।"
            else:
                recommendation = "You mentioned emergency symptoms but indicated they are not currently present. Still, consult a doctor if you have any concerns."

        return SafetyResult(
            is_emergency=is_emergency,
            triggered_rules=triggered,
            confidence=confidence,
            recommendation=recommendation,
            warning_signs=warning_signs
        )


safety_engine = EmergencySafetyEngine()
