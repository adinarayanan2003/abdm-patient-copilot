# ABDM Patient Copilot

An open-source conversational AI that connects to a patient's ABHA-linked health records and explains them in simple, vernacular Indian language.

## What It Does

1. Links to patient health records via ABHA ID (Ayushman Bharat Health Account)
2. Parses ABDM FHIR R4 bundles into readable health context
3. Answers patient questions about conditions, medications, lab results, and procedures
4. Works in 12+ Indian languages (Hindi, Tamil, Telugu, Bengali, Marathi, etc.)
5. Available via WhatsApp, voice, and companion app (coming soon)

## Quick Start

### Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs for the interactive API documentation.

### Run Tests

```bash
cd backend
pip install -e ".[dev]"
python -m pytest tests/ -v
```

## API Endpoints

### Health Check
```
GET /api/chat/health
```

### Chat
```
POST /api/chat/session          - Create new chat session
GET  /api/chat/session/{id}      - Get session details
DELETE /api/chat/session/{id}    - Delete session (DPDP compliance)
POST /api/chat/message           - Send message, get AI response
POST /api/chat/message/voice     - Send voice message
```

### ABDM Integration
```
POST /api/abdm/abha/verify       - Verify ABHA ID
POST /api/abdm/consent/request   - Request patient consent
GET  /api/abdm/consent/status/{id} - Check consent status
POST /api/abdm/consent/revoke/{id} - Revoke consent
POST /api/abdm/records/fetch     - Fetch health records
```

### Records
```
GET  /api/records/context/{session_id}         - Get active health context
POST /api/records/context/load-synthetic        - Load synthetic patient data
GET  /api/records/synthetic-patients            - List available synthetic patients
POST /api/records/explain                       - Explain a specific term/record
```

### Language
```
GET  /api/language/languages    - List supported languages
POST /api/language/translate    - Translate text
POST /api/language/tts          - Text-to-speech
POST /api/language/stt           - Speech-to-text
```

### WhatsApp
```
GET  /api/whatsapp/webhook      - Verify webhook
POST /api/whatsapp/webhook      - Receive messages
```

## Example Usage

```bash
# Create a session
curl -X POST http://localhost:8000/api/chat/session \
  -H "Content-Type: application/json" \
  -d '{"abha_id": "91441234567890", "language": "en"}'

# Load synthetic patient data (Ramesh Kumar - diabetes patient)
curl -X POST "http://localhost:8000/api/records/context/load-synthetic?session_id=<SESSION_ID>&patient_id=patient_1"

# Ask about test results
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id": "<SESSION_ID>", "content": "What does my HbA1c of 8.2% mean and why is it high?", "language": "en"}'

# Ask in Hindi
curl -X POST http://localhost:8000/api/chat/message \
  -H "Content-Type: application/json" \
  -d '{"session_id": "<SESSION_ID>", "content": "मेरी शुगर की रिपोर्ट का क्या मतलब है?", "language": "hi"}'
```

## Architecture

```
WhatsApp Bot / Mobile App / Web
          │
    ┌─────▼─────┐
    │  FastAPI   │ ─── LangGraph Conversation Engine
    │  Gateway   │ ─── Triage → Retrieve → Generate → Safety Check
    └─────┬─────┘
          │
    ┌─────▼──────────────────────────┐
    │  Services                       │
    │  ├── ABDM Client (HIE Gateway)  │
    │  ├── FHIR Record Parser         │
    │  ├── LLM Provider (Azure/GPT)   │
    │  ├── Language Pipeline          │
    │  ├── ChromaDB (Vector Store)    │
    │  └── Session Store              │
    └────────────────────────────────┘
```

## Synthetic Patients

Two synthetic patients are included for testing:

- **Patient 1 - Ramesh Kumar** (Type 2 Diabetes + Hypertension): HbA1c 8.2%, BP 148/92, on Metformin, Amlodipine, Atorvastatin
- **Patient 2 - Priya Patel** (Post C-Section Recovery): LSCS delivery, gestational diabetes resolved, iron supplements, TT vaccination

## Safety Features

- Emergency detection with immediate escalation
- Blocked diagnosis language ("you have been diagnosed with...")
- Flagged medication recommendations
- Automatic medical disclaimer in all responses
- Full audit trail for DPDP Act compliance
- No PHI in LLM context by default

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, LangGraph
- **LLM:** Azure OpenAI GPT-4o (configurable)
- **FHIR:** fhir.resources (Pydantic v2)
- **ABDM:** krama-core + custom gateway client
- **Languages:** Bhashini API + Sarvam AI + IndicTrans2
- **Vector Store:** ChromaDB
- **Session Store:** In-memory / Redis

## License

MIT
