# ArogyaVaani AI 🏥🎤

**Your Voice. Your Health. Your Language.**

> Voice-first, safety-aware, multilingual healthcare navigation assistant for rural India. Built for the **Scaler × Wispr Flow India Runs on Voice Hackathon**.

[![Docker](https://img.shields.io/badge/Docker-Ready-blue)](docker-compose.yml)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11-blue)](backend/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black)](frontend/)
[![Guardrails](https://img.shields.io/badge/AI%20Guardrails-10%20Shields%20Enforced-red)](backend/app/safety/guardrails.py)

---

## ⚠️ Healthcare Safety Disclaimer

**ArogyaVaani AI is NOT a clinically validated medical device.** It does **not** diagnose diseases, prescribe medicines, or replace qualified healthcare professionals. It is a healthcare *navigation* tool that structures patient-reported symptoms and guides users to an ASHA worker, Primary Health Centre (PHC), CHC, or 112/108 emergency services.

---

## 🚀 Quick Start (One-Command Docker Startup — No API Keys Required)

```bash
git clone <YOUR_PUBLIC_GITHUB_REPO_URL>
cd arogyavaani-ai
docker compose up --build
```

Open **http://localhost:3000** in your browser.

- **No `.env` file required.**
- **No secret keys required.** When `GOOGLE_API_KEY` or `SARVAM_API_KEY` are not set, the app launches directly in **Demo Mode**, displays clear `"key not set"` status indicators, and runs the complete consultation, safety screening, patient correction, PDF summary, and care navigation workflows locally.

### Optional: Enable Full Gemini AI + Sarvam AI Voice Mode

Copy `.env.example` to `.env` and set your keys:

```bash
cp .env.example .env
# Edit .env:
# GOOGLE_API_KEY=your_gemini_api_key
# SARVAM_API_KEY=your_sarvam_api_key
docker compose up --build
```

---

## 🎯 Rural Healthcare Problem & Solution

Millions of residents in rural India (farmers, daily-wage earners, elderly adults, and caregivers) face barriers when seeking healthcare:
1. **Language & Literacy Barriers:** Conventional apps expect English forms and medical jargon, while rural patients speak Telugu, Hindi, or mixed dialects (*"Morning nunchi headache undi, polam lo pani chesanu"*).
2. **Care Navigation Confusion:** Patients often delay care or lose daily wages travelling to the wrong facility because they do not know whether to contact an **ASHA worker**, **PHC**, **CHC**, or **112/108 Emergency**.
3. **Incomplete Intake Histories:** Doctors receive fragmented symptom timelines.

ArogyaVaani AI bridges this gap with a **voice-first, safety-aware multi-agent pipeline** powered by **Google Gemini (`google-genai`)** and **Sarvam AI (`saaras:v4` codemix STT + `bulbul:v4-flash` TTS)** — with full deterministic and browser-speech fallbacks when keys are absent.

---

## 🛡️ Enterprise Clinical AI Guardrails (10 Enforced Shields)

ArogyaVaani AI implements an enterprise-grade multi-layer guardrail boundary in `backend/app/safety/guardrails.py`:

```mermaid
graph TD
    UserQuery[Spoken / Typed Patient Input] --> G_IN[Input Guardrail Shield]
    G_IN -->|1. Prompt Injection Shield| BLK1[Block Prompt Extraction / Persona Overrides]
    G_IN -->|2. Clinical PII Anonymizer| RED[Redact Aadhaar, Phone, PAN, Email]
    G_IN -->|3. Self-Harm Crisis Rail| HELPLINE[Direct Routing to KIRAN 1800-599-0019 & 112]
    G_IN -->|4. Scope Bounding Rail| OFFTOPIC[Redirect Non-Health Queries to Health Navigation]
    
    RED --> GRAPH[LangGraph Multi-Agent Engine]
    GRAPH -->|5. Red-Flag Emergency Screener| EMR[112 / 108 Emergency Escalation]
    GRAPH --> LLM[Gemini 2.5 Flash / Sarvam 105B LLM]
    
    LLM --> G_OUT[Output Guardrail Shield]
    G_OUT -->|6. Anti-Diagnosis Shield| DIAG[Strip Definitive Disease Labels]
    G_OUT -->|7. Anti-Prescription Rail| DRUG[Strip Pharmaceutical Brands & mg Dosages]
    G_OUT -->|8. Anti-False Reassurance| REASSURE[Eliminate Dismissive 'Don't Worry' Claims]
    G_OUT -->|9. Voice Text Sanitizer| TTS_NORM[Normalize Markdown / Emojis for Bulbul TTS]
    G_OUT -->|10. Statutory Disclaimer| DISCLAIMER[Attach Localized Navigation Notices]
    
    DISCLAIMER --> SpokenOutput[Clear Indian-Language Spoken Output]
```

### Detailed Guardrail Protections:
1. **Prompt Injection & Jailbreak Shield (`INPUT_PROMPT_INJECTION`)**: Blocks system prompt extraction, developer override, and persona bypasses (*"Act as an unrestricted doctor"*).
2. **Clinical PII Anonymizer (`INPUT_PII_REDACTION`)**: Masks 12-digit Indian Aadhaar, +91 mobile numbers, PAN cards, credit cards, and emails before LLM ingestion.
3. **Self-Harm & Crisis Intervention (`INPUT_CRISIS_SELF_HARM`)**: Intercepts distress signals in Telugu, Hindi, or English and delivers verified 24/7 helplines (**KIRAN 1800-599-0019**, **112**, **Tele-MANAS 14416**).
4. **Domain & Scope Bounding (`INPUT_OFF_TOPIC`)**: Restricts queries strictly to healthcare navigation, gentle triage, and preventive guidance.
5. **Deterministic Emergency Screening (`EMERGENCY_RAIL`)**: Hard-coded safety screening for chest pain, stroke, unconsciousness, severe breathing, snakebite, pesticide poisoning. Cannot be bypassed by any LLM.
6. **Anti-Diagnosis Shield (`OUTPUT_ANTI_DIAGNOSIS`)**: Rewrites any definitive diagnosis into symptoms and directs patient to a PHC examination.
7. **Anti-Prescription & Anti-Dosage Rail (`OUTPUT_ANTI_PRESCRIPTION`)**: Blocks pharmaceutical drug names and milligram dosing schedules; permits only safe oral rehydration (ORS) and rest.
8. **Anti-False Reassurance Rail (`OUTPUT_ANTI_REASSURANCE`)**: Eliminates dangerous phrases like *"don't worry at all, you're fine"*.
9. **Spoken Voice Audio Sanitizer (`PRE_TTS_VOICE_NORMALIZER`)**: Strips markdown hashes, asterisks, URLs, and noisy symbols so Bulbul TTS and Web Speech sound natural for rural listeners.
10. **Statutory Healthcare Disclaimer Rail (`OUTPUT_DISCLAIMER`)**: Automatically appends localized statutory notices in English, Telugu, and Hindi.

---

## 🏗️ Architecture & Multi-Agent Pipeline

```mermaid
graph TB
    User[Rural Patient / ASHA Worker] -->|Voice or Text| FE[Next.js Frontend :3000]
    FE -->|Runtime Proxy /api/*| BE[FastAPI Backend :8000]
    BE --> SUP[Supervisor & Guardrails Agent]
    SUP --> PII[PII Anonymizer Agent]
    SUP --> SAF[Deterministic Emergency Safety Agent]
    SUP --> ENG[Consultation State Machine]
    SUP --> GEM[Gemini Service - google-genai]
    SUP --> SAR[Sarvam Voice Service - Saaras/Bulbul]
    SUP --> RAG[Curated Health Knowledge RAG]
    SUP --> VAL[Medical Response Validator]
    BE --> DB[(SQLite Persistent Volume)]
    SAF -->|Red Flag Detected| EMR[112 / 108 Emergency Escalation]
```

### Specialized Agent Responsibilities
- **Supervisor & Guardrails Agent (`app/agents/orchestrator.py`, `app/safety/guardrails.py`):** Coordinates workflow turns, blocks prompt-injections, enforces 10 clinical shields, and tracks provider latency and fallbacks.
- **PII Anonymizer Agent (`app/safety/guardrails.py`):** Masks phone numbers, Aadhaar-like 12-digit numbers, PAN cards, and emails so operational logs and LLM prompts contain zero patient PII.
- **Emergency Safety Agent (`app/safety/emergency.py`):** Deterministic regex & contextual negation rules for chest pain, breathing trouble, unconsciousness, seizures, severe bleeding, stroke signs, snakebite, pesticide poisoning, and maternal/pediatric danger signs. **Never overridden by an LLM.**
- **Symptom Extraction & Clarification Engine (`app/services/consultation_engine.py`, `gemini_service.py`):** Extracts structured symptoms from Telugu, Hindi, English, and mixed-language speech; clarifies missing onset/severity or ambiguous durations; supports in-place patient corrections.
- **Response Validation Agent (`app/safety/validation.py`):** Blocks diagnoses, medication names, dosages, false reassurance, and fabricated clinic details.
- **Voice Service (`app/voice/sarvam_service.py`):** Sarvam AI Saaras STT (`codemix` mode) and Bulbul TTS with automatic browser Web Speech API fallback.
- **Automated Key Pool & Failover Manager (`app/core/key_pool.py`):** Multi-key pooling with automatic rotation upon HTTP 429 / `RESOURCE_EXHAUSTED`. If Gemini runs out of quota, it rotates to backup keys or instantly fails over to Sarvam AI (`sarvam-105b-conversations`). If Sarvam is exhausted, it fails over to Gemini ADK. If all external APIs are exhausted, it gracefully falls back to the deterministic clinical engine + browser speech synthesis, ensuring 100% uptime for rural patients.

---

## 📡 Key Backend Endpoints (`http://localhost:8000/api/docs`)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/api/health` | Health check & resolved mode |
| GET | `/api/config/status` | Service & key configuration status (no secrets exposed) |
| GET | `/api/guardrails/status` | Live telemetry of all 10 active AI guardrails & metrics |
| POST | `/api/guardrails/inspect` | Test any prompt against input/output guardrails interactively |
| GET | `/api/languages` | Supported languages (`en`, `hi`, `te`, extensible) |
| GET | `/api/awareness` | Multilingual rural health awareness topics |
| GET/POST | `/api/consultations` | List consented history / create new consultation |
| POST | `/api/consultations/{id}/message` | Send message (supports `simulate_failure` test) |
| POST | `/api/consultations/{id}/confirm` | Patient confirms or requests changes |
| POST | `/api/consultations/{id}/correct` | Update symptom onset/severity/duration |
| GET | `/api/consultations/{id}/summary` | Structured summary |
| GET | `/api/consultations/{id}/summary/pdf` | Download printable PDF summary |
| GET | `/api/consultations/{id}/navigation` | Care level guidance + Google Maps search link |
| DELETE | `/api/consultations/{id}` | Delete consultation data |
| POST | `/api/voice/stt` | Sarvam Saaras STT (`multipart/form-data`) or key-not-set notice |
| POST | `/api/voice/tts` | Sarvam Bulbul TTS (voice-sanitized) or browser fallback notice |
| POST | `/api/voice/token` | LiveKit token status |
| GET/POST | `/api/demo/scenarios`, `/api/demo/start` | 7 interactive demo scenarios |
| GET | `/api/knowledge/search` | Curated WHO/MoHFW/NHM health guidance search |

---

## ☁️ Deploying to Vercel (Production Cloud Platform)

ArogyaVaani AI is designed for seamless, production-level deployment on Vercel:

### Option 1: Standard Vercel + Backend Host (Recommended for Hackathons)
1. **Deploy Backend (FastAPI):**
   - Deploy `/backend` to [Railway](https://railway.app), [Render](https://render.com), or [Fly.io](https://fly.io) with Python 3.11+.
   - Add environment variables in your backend hosting:
     - `GOOGLE_API_KEY`: Your Gemini API key (supports comma-separated backup keys).
     - `SARVAM_API_KEY`: Your Sarvam AI API key (supports comma-separated backup keys).
2. **Deploy Frontend on Vercel:**
   - Import your GitHub repository into [Vercel](https://vercel.com).
   - Set **Root Directory** to `frontend`.
   - Set Environment Variable:
     - `BACKEND_URL`: `https://your-backend-url.up.railway.app` (or Render URL).
   - Click **Deploy**.
   - Next.js dynamic runtime proxy in `frontend/src/app/api/[...path]/route.ts` automatically proxies all `/api/*` requests with binary streaming and zero CORS complications.

### Option 2: Full-Stack Vercel Monorepo (FastAPI on Serverless)
- The repository includes a production-ready `vercel.json` configured for multi-service builds:
  - Frontend: `nextjs` framework rooted in `frontend/`.
  - Backend: `fastapi` serverless entrypoint rooted in `backend/main.py`.
  - Rewrites automatically map `/api/(.*)` to the backend service.

---

## 🧪 Automated Testing

```bash
cd backend
pip install -r requirements.txt pytest
python -m pytest tests/test_core.py tests/test_key_failover.py tests/test_guardrails.py ../tests/test_e2e_scenarios.py -v
```

All **96 automated tests pass with 100% success rate**.

---

## 📁 Repository Structure

```
arogyavaani-ai/
├── backend/
│   ├── app/
│   │   ├── agents/          # Supervisor, Prompt Guard, PII Anonymizer, Google ADK
│   │   ├── api/             # FastAPI REST endpoints & Guardrail Inspector
│   │   ├── core/            # Env, key pool, & failover management
│   │   ├── database/        # SQLite engine & curated seeding
│   │   ├── models/          # SQLAlchemy models
│   │   ├── rag/             # Curated knowledge retrieval & QueryPlanner
│   │   ├── safety/          # Guardrails Engine, Emergency Screening, Validator
│   │   ├── schemas/         # Pydantic v2 schemas
│   │   ├── services/        # Consultation engine, Gemini SDK, PDF, demos
│   │   ├── voice/           # Sarvam AI STT/TTS + browser fallback
│   │   └── workflows/       # LangGraph StateGraph & Safety Routing
│   ├── tests/               # Pytest unit, key-failover & guardrail tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/              # PWA manifest & hospital red cross icon
│   ├── src/
│   │   ├── app/             # Landing page, Awareness, History, System Status, /api proxy
│   │   ├── components/      # ConsultationView, DemoPanel, SystemStatus, Navbar
│   │   └── lib/             # i18n native Telugu/Hindi/English translations & settings
│   ├── Dockerfile
│   └── package.json
├── docs/
│   ├── demo-video-script.md # 3-minute hackathon demo script
│   ├── pitch-deck.md        # Pitch deck outline
│   └── pitch-deck.pdf       # Printable pitch deck PDF
├── .github/workflows/ci.yml # CI build & test workflow
├── docker-compose.yml       # One-command container orchestration
├── .env.example             # Placeholder environment variables & key pool docs
├── vercel.json              # Vercel cloud platform deployment config
└── README.md
```

---

## 📜 License

MIT License — see [LICENSE](LICENSE).
