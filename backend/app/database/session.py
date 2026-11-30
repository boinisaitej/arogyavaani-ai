"""
ArogyaVaani AI - Database Session Management
Automatic initialization, creates tables and seeds knowledge base.
"""
import os
import threading
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.models.database import Base
from app.core.config import settings


# Ensure local SQLite directory exists when writing to relative ./data (skipped on /tmp or PostgreSQL)
if settings.DATABASE_URL.startswith("sqlite:///./data"):
    os.makedirs("data", exist_ok=True)
elif settings.DATABASE_URL.startswith("sqlite:////tmp"):
    os.makedirs("/tmp", exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
_init_lock = threading.Lock()
_db_initialized = False


def init_db():
    """Create all tables, apply safe column upgrades, and seed knowledge base."""
    global _db_initialized
    from sqlalchemy import text
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        with engine.begin() as conn:
            cols = [row[1] for row in conn.execute(text("PRAGMA table_info(consultations)")).fetchall()]
            if cols and "location_hint" not in cols:
                conn.execute(text("ALTER TABLE consultations ADD COLUMN location_hint VARCHAR"))
    seed_knowledge_base()
    _db_initialized = True


def ensure_db_initialized():
    """Idempotent lazy DB initialization for serverless cold starts."""
    global _db_initialized
    if _db_initialized:
        return
    with _init_lock:
        if not _db_initialized:
            init_db()


def get_db():
    """Dependency for FastAPI routes."""
    ensure_db_initialized()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_knowledge_base():
    """Seed the knowledge base with curated healthcare guidance from JSON (with inline fallback)."""
    import json
    from pathlib import Path
    from app.models.database import KnowledgeDocument
    db = SessionLocal()
    try:
        existing = db.query(KnowledgeDocument).count()
        if existing > 0:
            return

        json_candidates = [
            Path(__file__).resolve().parent.parent / "rag" / "curated_guidance.json",
            Path(__file__).resolve().parents[3] / "knowledge" / "curated_guidance.json",
        ]
        for path in json_candidates:
            if path.exists():
                entries = json.loads(path.read_text(encoding="utf-8"))
                docs = [
                    KnowledgeDocument(
                        title=e["title"],
                        source_url=e.get("source_url", ""),
                        content=e["content"],
                        language=e.get("language", "en"),
                        tags=e.get("tags", ""),
                        review_status=e.get("review_status", "curated"),
                    )
                    for e in entries
                ]
                db.add_all(docs)
                db.commit()
                return

        documents = [
            KnowledgeDocument(
                title="Emergency Warning Signs",
                source_url="https://www.who.int/emergencies",
                content="""Emergency warning signs that require immediate medical attention:
- Severe difficulty breathing or shortness of breath
- Persistent chest pain or pressure
- Sudden confusion or inability to stay awake
- Severe or persistent vomiting
- Seizures or convulsions
- Sudden severe headache with stiff neck
- Sudden weakness on one side of body
- Sudden difficulty speaking
- Severe bleeding that won't stop
- Signs of severe dehydration in children
- Unconsciousness or unresponsiveness
- Severe allergic reaction (swelling of face/throat, difficulty breathing)
- Poisoning or suspected poisoning
- Severe burns
- Snake bite or animal bite with swelling

If any of these signs are present, call 112 (India Emergency) or go to the nearest emergency hospital immediately.
Do not wait. Do not try home remedies for emergencies.""",
                language="en",
                tags="emergency,warning,urgent,critical",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="అత్యవసర హెచ్చరిక సంకేతాలు",
                source_url="https://www.who.int/emergencies",
                content="""వెంటనే వైద్య సహాయం అవసరమైన అత్యవసర హెచ్చరిక సంకేతాలు:
- తీవ్రమైన శ్వాస ఇబ్బంది
- నిరంతర ఛాతీ నొప్పి లేదా ఒత్తిడి
- అకస్మాత్తుగా గందరగోళం లేదా మెలకువగా ఉండలేకపోవడం
- తీవ్రమైన లేదా నిరంతర వాంతులు
- మూర్ఛలు
- అకస్మాత్తుగా తీవ్రమైన తలనొప్పి
- శరీరం ఒక వైపు అకస్మాత్తుగా బలహీనత
- అకస్మాత్తుగా మాట్లాడలేకపోవడం
- తీవ్రమైన రక్తస్రావం ఆగకపోవడం
- స్పృహ కోల్పోవడం

ఈ సంకేతాలు ఉంటే, వెంటనే 112కి కాల్ చేయండి లేదా సమీపంలోని అత్యవసర ఆసుపత్రికి వెళ్ళండి.""",
                language="te",
                tags="emergency,warning,urgent,telugu",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="Common Symptoms - Headache",
                source_url="https://www.nhm.gov.in",
                content="""Headache Guidance:
- Headaches are very common and usually not serious
- Most headaches improve with rest, hydration, and avoiding bright light
- Keep track of when headaches occur and how long they last

When to see a doctor:
- Headache that is the worst you have ever had
- Headache with fever and stiff neck
- Headache after a head injury
- Headache with confusion or vision changes
- Headache that wakes you from sleep
- Headache that gets worse over days
- Headache with weakness or numbness

Precautions:
- Drink plenty of water (at least 8 glasses a day)
- Get enough sleep (7-8 hours)
- Take breaks from screen time
- Avoid working in extreme heat without protection
- Eat regular meals, don't skip breakfast""",
                language="en",
                tags="headache,common,precaution",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="Common Symptoms - Fever",
                source_url="https://www.nhm.gov.in",
                content="""Fever Guidance:
- Fever is the body's natural response to infection
- Most fevers resolve on their own within a few days
- Stay hydrated and rest

When to see a doctor:
- Fever above 103°F (39.4°C)
- Fever lasting more than 3 days
- Fever with severe headache and stiff neck
- Fever with rash
- Fever with difficulty breathing
- Fever in children under 3 months
- Fever with confusion
- Fever after travel to malaria-endemic area

Precautions:
- Drink plenty of fluids (water, ORS, coconut water)
- Rest at home
- Wear light clothing
- Use a damp cloth on forehead
- Monitor temperature regularly
- Seek medical attention if fever persists""",
                language="en",
                tags="fever,common,precaution,infection",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="Healthcare Navigation - Care Levels in India",
                source_url="https://www.nhm.gov.in",
                content="""Healthcare Navigation Guide for Rural India:

1. ASHA Worker (Accredited Social Health Activist):
   - First point of contact in villages
   - Can help with basic health advice
   - Can help arrange transport to PHC
   - Available for maternal and child health

2. Primary Health Centre (PHC):
   - Available at block level
   - Basic medical facilities
   - Outpatient care
   - Immunization and preventive care
   - Refer to district hospital if needed

3. Community Health Centre (CHC):
   - 30-bed hospital at block level
   - Specialist services
   - Emergency care
   - Surgery facilities

4. District Hospital:
   - Full range of medical services
   - Specialist doctors
   - Surgery and ICU
   - Blood bank

5. Emergency Services:
   - Dial 112 for all emergencies
   - 108 Ambulance service
   - Nearest district/teaching hospital

Important: Always carry any previous medical records.
If unsure, start with PHC or ASHA worker.""",
                language="en",
                tags="navigation,care_level,rural,india",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="Heat-Related Illness for Farmers",
                source_url="https://www.who.int/health-topics/heat",
                content="""Heat-Related Illness Prevention for Agricultural Workers:

Symptoms of heat exhaustion:
- Heavy sweating
- Weakness and tiredness
- Dizziness
- Headache
- Nausea or vomiting
- Muscle cramps
- Fast heartbeat

Symptoms of heat stroke (EMERGENCY):
- Body temperature above 104°F (40°C)
- Confusion or altered mental state
- Loss of consciousness
- Hot, dry skin (no sweating)
- Seizures

Prevention:
- Drink water every 15-20 minutes while working
- Take rest breaks in shade every hour
- Avoid working during peak heat (12 PM - 3 PM)
- Wear light, loose-fitting clothing
- Wear a hat or head covering
- Eat light meals with salt
- Watch for symptoms in co-workers

First Aid:
- Move to shade immediately
- Remove extra clothing
- Cool with water
- Give small sips of water if conscious
- Call for help if symptoms are severe""",
                language="en",
                tags="heat,farmer,agricultural,prevention,rural",
                review_status="curated"
            ),
            KnowledgeDocument(
                title="सामान्य लक्षण - बुखार",
                source_url="https://www.nhm.gov.in",
                content="""बुखार मार्गदर्शिका:
- बुखार शरीर की संक्रमण से लड़ने की प्राकृतिक प्रतिक्रिया है
- अधिकांश बुखार कुछ दिनों में अपने आप ठीक हो जाते हैं
- पानी पीते रहें और आराम करें

डॉक्टर को कब दिखाएं:
- 103°F (39.4°C) से ऊपर बुखार
- 3 दिन से अधिक बुखार
- बुखार के साथ तेज सिरदर्द और गर्दन अकड़ना
- बुखार के साथ दाने
- बुखार के साथ सांस लेने में कठिनाई
- 3 महीने से कम उम्र के बच्चों में बुखार

सावधानियां:
- खूब पानी पिएं (पानी, ORS, नारियल पानी)
- घर पर आराम करें
- हल्के कपड़े पहनें
- माथे पर गीला कपड़ा रखें
- नियमित रूप से तापमान जांचें""",
                language="hi",
                tags="fever,common,hindi",
                review_status="curated"
            ),
        ]

        db.add_all(documents)
        db.commit()
    finally:
        db.close()
