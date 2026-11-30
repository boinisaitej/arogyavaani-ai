"""
ArogyaVaani AI - Demo Scenarios
Predefined demo scenarios that work without any API keys.
Uses real application state transitions and backend logic.
"""
from typing import Dict, List


DEMO_SCENARIOS = {
    "rural_farmer": {
        "id": "rural_farmer",
        "name": "Rural Farmer (Telugu-English Mix)",
        "description": "A farmer from Telangana reports headache and dizziness after working in the field. Demonstrates mixed-language understanding, symptom extraction, and care navigation.",
        "language": "te",
        "steps": [
            {
                "step": 1,
                "user_input": "Telugu lo matladandi",
                "expected_action": "switch_language",
                "expected_language": "te",
                "description": "Patient requests Telugu language"
            },
            {
                "step": 2,
                "user_input": "avunu, agree",
                "expected_action": "consent",
                "description": "Patient gives consent"
            },
            {
                "step": 3,
                "user_input": "naa kosame",
                "expected_action": "patient_id",
                "expected_relationship": "self",
                "description": "Consultation is for self"
            },
            {
                "step": 4,
                "user_input": "35 years",
                "expected_action": "age_group",
                "expected_age": "adult",
                "description": "Patient age group"
            },
            {
                "step": 5,
                "user_input": "Morning nunchi headache undi, konchem kallu tirugutunnayi. Polam lo pani chesanu.",
                "expected_action": "symptom_collection",
                "expected_symptoms": ["headache", "dizziness"],
                "description": "Patient describes symptoms in mixed Telugu-English"
            },
            {
                "step": 6,
                "user_input": "ee rojey morning nunchi",
                "expected_action": "clarification_onset",
                "description": "Patient clarifies onset"
            },
            {
                "step": 7,
                "user_input": "moderate ga undi",
                "expected_action": "clarification_severity",
                "description": "Patient clarifies severity"
            },
            {
                "step": 8,
                "user_input": "avunu, correct ga artham chesukunnaru",
                "expected_action": "confirmation",
                "description": "Patient confirms the summary"
            }
        ]
    },
    "emergency_chest_pain": {
        "id": "emergency_chest_pain",
        "name": "Emergency - Chest Pain",
        "description": "Patient reports chest pain and breathing difficulty. Demonstrates emergency detection and immediate escalation.",
        "language": "en",
        "steps": [
            {
                "step": 1,
                "user_input": "yes, I agree",
                "expected_action": "consent",
                "description": "Patient gives consent"
            },
            {
                "step": 2,
                "user_input": "for myself",
                "expected_action": "patient_id",
                "description": "Consultation for self"
            },
            {
                "step": 3,
                "user_input": "55 years old",
                "expected_action": "age_group",
                "description": "Patient age"
            },
            {
                "step": 4,
                "user_input": "I have severe chest pain and I can't breathe properly",
                "expected_action": "emergency_escalation",
                "expected_emergency": True,
                "description": "Emergency symptoms trigger immediate escalation"
            }
        ]
    },
    "patient_correction": {
        "id": "patient_correction",
        "name": "Patient Correction",
        "description": "Patient corrects symptom onset from today to yesterday. Demonstrates correction handling.",
        "language": "en",
        "steps": [
            {
                "step": 1,
                "user_input": "yes",
                "expected_action": "consent",
                "description": "Consent"
            },
            {
                "step": 2,
                "user_input": "myself",
                "expected_action": "patient_id",
                "description": "For self"
            },
            {
                "step": 3,
                "user_input": "30",
                "expected_action": "age_group",
                "description": "Age"
            },
            {
                "step": 4,
                "user_input": "I have fever since this morning and body pain",
                "expected_action": "symptom_collection",
                "description": "Initial symptoms"
            },
            {
                "step": 5,
                "user_input": "No, actually the fever started yesterday evening, not this morning",
                "expected_action": "correction",
                "description": "Patient corrects onset"
            }
        ]
    },
    "noisy_environment": {
        "id": "noisy_environment",
        "name": "Noisy Environment",
        "description": "Simulates unclear speech recognition. System asks for repetition without losing context.",
        "language": "en",
        "steps": [
            {
                "step": 1,
                "user_input": "yes",
                "expected_action": "consent",
                "description": "Consent"
            },
            {
                "step": 2,
                "user_input": "myself",
                "expected_action": "patient_id",
                "description": "For self"
            },
            {
                "step": 3,
                "user_input": "40",
                "expected_action": "age_group",
                "description": "Age"
            },
            {
                "step": 4,
                "user_input": "...",
                "expected_action": "unclear_speech",
                "description": "Unclear input - system asks to repeat"
            },
            {
                "step": 5,
                "user_input": "I have a bad cough and cold for three days",
                "expected_action": "symptom_collection",
                "description": "Clear input after retry"
            }
        ]
    },
    "misheard_duration": {
        "id": "misheard_duration",
        "name": "Misheard Duration",
        "description": "System identifies ambiguity between 'two days' and 'ten days' and asks for clarification.",
        "language": "en",
        "steps": [
            {
                "step": 1,
                "user_input": "yes",
                "expected_action": "consent",
                "description": "Consent"
            },
            {
                "step": 2,
                "user_input": "myself, 25 years",
                "expected_action": "patient_id",
                "description": "Self, age"
            },
            {
                "step": 3,
                "user_input": "stomach pain for to days",
                "expected_action": "ambiguous_duration",
                "description": "Ambiguous: 'to days' could be 'two days' or 'today'"
            }
        ]
    },
    "hindi_consultation": {
        "id": "hindi_consultation",
        "name": "Hindi Consultation",
        "description": "Full consultation in Hindi for a patient with fever and body pain.",
        "language": "hi",
        "steps": [
            {
                "step": 1,
                "user_input": "Hindi mein baat karo",
                "expected_action": "switch_language",
                "expected_language": "hi",
                "description": "Patient requests Hindi"
            },
            {
                "step": 2,
                "user_input": "haan, theek hai",
                "expected_action": "consent",
                "description": "Consent in Hindi"
            },
            {
                "step": 3,
                "user_input": "mera liye, 45 saal",
                "expected_action": "patient_id",
                "description": "Self, age in Hindi"
            },
            {
                "step": 4,
                "user_input": "kal raat se bukhar hai aur poora badan dard kar raha hai",
                "expected_action": "symptom_collection",
                "description": "Symptoms in Hindi"
            }
        ]
    },
    "no_api_keys": {
        "id": "no_api_keys",
        "name": "No API Keys Demo",
        "description": "Demonstrates the full application workflow using only the local deterministic engine. No external services needed.",
        "language": "en",
        "steps": [
            {
                "step": 1,
                "user_input": "yes, I consent",
                "expected_action": "consent",
                "description": "Consent"
            },
            {
                "step": 2,
                "user_input": "for myself, 30 years old",
                "expected_action": "patient_id",
                "description": "Self identification"
            },
            {
                "step": 3,
                "user_input": "I have headache and dizziness since morning. I was working in the field.",
                "expected_action": "symptom_collection",
                "description": "Symptom collection"
            },
            {
                "step": 4,
                "user_input": "moderate",
                "expected_action": "clarification_severity",
                "description": "Severity clarification"
            },
            {
                "step": 5,
                "user_input": "yes, that is correct",
                "expected_action": "confirmation",
                "description": "Confirm summary"
            }
        ]
    }
}


def get_all_scenarios() -> List[Dict]:
    """Get all demo scenarios."""
    return [
        {
            "id": s["id"],
            "name": s["name"],
            "description": s["description"],
            "language": s["language"],
            "step_count": len(s["steps"])
        }
        for s in DEMO_SCENARIOS.values()
    ]


def get_scenario(scenario_id: str) -> Dict:
    """Get a specific scenario."""
    return DEMO_SCENARIOS.get(scenario_id, {})
