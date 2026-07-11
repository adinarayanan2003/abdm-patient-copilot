# ABDM Patient Copilot — Build Plan

## Project Overview

An open-source conversational AI that connects to a patient's ABHA-linked health records and explains them in simple, vernacular Indian language.

**Core promise:** "Your health records, explained in your language."

### How it differs from Stanford's LLM on FHIR

| Stanford | ABDM Patient Copilot (India) |
|---|---|
| iOS-only (Swift/SwiftUI) | WhatsApp-first + Android + Web |
| FHIR R4 (US Core) | ABDM profiles (based on FHIR R4 + India extensions) |
| Apple HealthKit data source | ABHA ID + uploaded records + ABDM HIE gateway |
| English only | 12+ Indian languages (Bhashini + Sarvam AI) |
| Research demo | Production-grade open-source tool |
| In-app chat only | WhatsApp + voice + in-app chat |

---

## Architecture

```
WhatsApp Bot / Mobile App / Web
          │
    ┌─────▼─────┐
    │  FastAPI   │ ─── LangGraph Conversation Engine
    │  Gateway   │ ─── Triage → Retrieve → Generate → Safety → Translate
    └─────┬─────┘
          │
    ┌─────▼──────────────────────────────┐
    │  Services                           │
    │  ├── ABDM Client (HIE Gateway)      │
    │  ├── FHIR Record Parser (24 types)  │
    │  ├── LLM Provider (Azure/GPT/Ollama)│
    │  ├── Language Pipeline (12 langs)   │
    │  ├── WhatsApp Bridge (Cloud API)    │
    │  ├── ChromaDB (Vector Store)        │
    │  └── Session Store + Audit Logger    │
    └─────────────────────────────────────┘
```

## What's Built

### Phase 1: Core Backend ✅
- FastAPI application with 46 passing unit + integration tests
- ABDM gateway client (sandbox + demo mode)
- FHIR R4 bundle parser (Composition, Patient, Practitioner, Organization,
  Condition, MedicationRequest, Observation, Procedure, AllergyIntolerance,
  Immunization, Encounter, FamilyMemberHistory)
- LangGraph conversation engine (triage → retrieve → generate → safety)
- Safety guardrails (blocks diagnosis language, flags medication recs,
  mandatory disclaimers in 6 languages)
- Language pipeline (translation, STT, TTS stubs for Bhashini/Sarvam)
- ChromaDB vector store for health record embeddings
- DPDP-compliant audit logger
- 2 synthetic ABDM-format FHIR patient bundles

### Phase 2: WhatsApp Bot ✅
- WhatsApp Cloud API client (Meta Graph API v22)
- Multi-language templates (English + 5 Indian languages)
- Session bridge (WhatsApp messages → backend conversation engine)
- Interactive menus (conditions, medications, labs)
- Emergency detection with immediate alert
- Webhook verification and message processing

### Phase 3: Mobile App (React Native/Expo) ✅
- ABHA login screen with language picker
- Demo mode with synthetic patients
- Chat interface with quick actions
- Health records viewer with tap-to-explain
- API client with session persistence
- Clinical design system (navy + teal + white)

---

## Quick Start

```bash
# Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Tests
python -m pytest tests/ -v

# Mobile app
cd mobile
npm install
npx expo start

# Docker
cp .env.example .env
docker-compose up
```

## API Endpoints

```
Health:       GET  /api/chat/health
Chat:         POST /api/chat/session
              GET  /api/chat/session/{id}
              DELETE /api/chat/session/{id}
              POST /api/chat/message
              POST /api/chat/message/voice
ABDM:         POST /api/abdm/abha/verify
              POST /api/abdm/consent/request
              GET  /api/abdm/consent/status/{id}
              POST /api/abdm/records/fetch
Records:      POST /api/records/context/load-synthetic
              GET  /api/records/synthetic-patients
              POST /api/records/explain
Language:     GET  /api/language/languages
              POST /api/language/translate
              POST /api/language/tts
              POST /api/language/stt
WhatsApp:     GET  /api/whatsapp/webhook
              POST /api/whatsapp/webhook
```

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, LangGraph
- **LLM:** Azure OpenAI GPT-4o (configurable)
- **FHIR:** fhir.resources (Pydantic v2)
- **ABDM:** krama-core + custom gateway client
- **Languages:** Bhashini API + Sarvam AI + IndicTrans2
- **Vector Store:** ChromaDB
- **Session Store:** In-memory / Redis
- **WhatsApp:** Meta Cloud API v22 (official, ToS-compliant)
- **Mobile:** React Native / Expo
- **Docker:** Compose for backend + Redis

## Next Phases

- **Phase 4:** Voice-first interface (LiveKit/Twilio IVR integration)
- **Phase 5:** Production ABDM integration (Fidelius encryption, real sandbox)
- **Phase 6:** On-device LLM (llama.cpp Android bindings for offline mode)
- **Phase 7:** Hospital dashboard & clinician review workflow

## License

MIT
