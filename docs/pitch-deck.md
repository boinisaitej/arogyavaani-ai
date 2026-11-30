# ArogyaVaani AI — Hackathon Pitch Deck Outline

## Slide 1: Project Introduction
- **Project Name:** ArogyaVaani AI
- **Tagline:** Your Voice. Your Health. Your Language.
- **Event:** Scaler × Wispr Flow India Runs on Voice Hackathon
- **Overview:** A voice-first, safety-aware, multilingual healthcare navigation assistant designed for rural and underserved Indian communities.

## Slide 2: Problem and Solution
- **The Rural Healthcare Gap:**
  - Language barriers: Medical forms and apps expect English; patients speak Telugu, Hindi, regional dialects, and code-mixed phrases.
  - Limited literacy & navigation confusion: Patients do not know whether to visit an ASHA worker, Primary Health Centre (PHC), CHC, or emergency hospital.
  - Lost daily wages: Travelling to the wrong facility costs rural daily-wage workers income and time.
- **Our Solution:**
  - Conversational voice guidance in Telugu, Hindi, and English (including mixed speech like *"Morning nunchi headache undi"*).
  - Adaptive symptom clarification, deterministic emergency screening, patient-confirmed summaries, and care-level navigation.

## Slide 3: Target Users and Impact
- **Primary Users:** Rural Indian residents, farmers & agricultural workers, daily-wage earners, older adults, parents/caregivers, and ASHA workers.
- **Proposed Initial Pilot (Proposed Estimate — Not Existing Adoption):**
  - Target: Approximately 5,000 potential users across 10 rural villages in Telangana/Andhra Pradesh through supervised ASHA worker and PHC collaboration.

## Slide 4: Product Demonstration and Features
- Multilingual voice & text consultation (Telugu, Hindi, English).
- Real-time symptom extraction & adaptive one-question-at-a-time clarification.
- Patient correction support (updating onset, severity, duration without duplicating records).
- Instant emergency escalation (112 / 108) with clickable call action.
- Consent-based saved history, PDF symptom summary export, and Google Maps care facility search.

## Slide 5: Technology and Dependencies
- **Frontend:** Next.js 14 (TypeScript, Tailwind CSS, PWA-ready, Web Speech API fallback).
- **Backend:** Python FastAPI, Pydantic, SQLAlchemy, SQLite (zero-config persistent volume).
- **AI & Voice:** Google Gemini Flash (`google-genai` SDK) + Sarvam AI (`saaras:v4` STT in `codemix` mode + `bulbul:v4-flash` TTS) + optional LiveKit & Qdrant.
- **Resilience & Cost Strategy:** If Gemini, Sarvam, LiveKit, or Qdrant are unconfigured, rate-limited, or timing out, the system automatically activates browser speech fallbacks, local curated keyword RAG, and a deterministic consultation engine — starting cleanly with zero API keys.

## Slide 6: Safety and Reliability
- **Deterministic Emergency Engine:** Regex & contextual negation rules screen every patient turn and can NEVER be downgraded by an LLM.
- **Response Validation:** Blocks medical diagnoses, prescriptions, dosages, false reassurance, and fabricated hospital details.
- **Privacy & Compliance:** Inspired by clinical multi-agent anonymization pipelines — PII redaction in operational logs, explicit patient consent before saving consultations, and instant deletion.
- **Clinical Limitation:** Prototype for healthcare navigation only; NOT a certified medical device.

## Slide 7: Launch and Growth Plan
1. Supervised pilot testing with community health volunteers and ASHA workers.
2. Primary Health Centre (PHC) workflow validation with doctors reviewing patient PDF summaries.
3. Regional language expansion (Tamil, Kannada, Marathi, Bengali via Sarvam AI).
4. Public health organization partnerships and offline-tolerant edge deployment.

## Slide 8: Impact Measurement (Proposed Pilot Targets)
- Voice consultation completion rate target: > 80% in supervised village trials.
- Patient-confirmed symptom extraction accuracy target: > 85% agreement with clinician intake.
- Emergency red-flag recall target on reviewed test cases: 100% deterministic trigger coverage.
- Routing agreement target with clinician-reviewed care navigation guidelines.

## Slide 9: Conclusion
- **Vision:** Every citizen deserves safe, clear healthcare navigation in their own voice and language — regardless of literacy or location.
- **Run Locally in One Command:** `docker compose up --build` → `http://localhost:3000` (works without API keys).
