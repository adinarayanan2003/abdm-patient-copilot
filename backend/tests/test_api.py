from __future__ import annotations

import json
import os

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SYNTHETIC_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "data", "synthetic_patients")


def test_health_endpoint():
    response = client.get("/api/chat/health")
    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True


def test_create_session():
    response = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    assert response.status_code == 200
    data = response.json()
    assert "session_id" in data
    assert data["language"] == "en"


def test_send_message_no_records():
    session_resp = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    session_id = session_resp.json()["session_id"]

    response = client.post("/api/chat/message", json={
        "session_id": session_id,
        "content": "What does my HbA1c of 8.2 mean?",
        "language": "en",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "assistant"
    assert len(data["content"]) > 0
    assert data["safety_passed"] is True


def test_send_message_with_records():
    session_resp = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    session_id = session_resp.json()["session_id"]

    load_resp = client.post("/api/records/context/load-synthetic", params={
        "session_id": session_id,
        "patient_id": "patient_1",
    })
    assert load_resp.status_code == 200

    response = client.post("/api/chat/message", json={
        "session_id": session_id,
        "content": "What does my HbA1c result mean and why is it high?",
        "language": "en",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "assistant"
    assert data["safety_passed"] is True


def test_emergency_message():
    session_resp = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    session_id = session_resp.json()["session_id"]

    response = client.post("/api/chat/message", json={
        "session_id": session_id,
        "content": "I have severe chest pain and can't breathe",
        "language": "en",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["emergency_detected"] is True


def test_languages_endpoint():
    response = client.get("/api/language/languages")
    assert response.status_code == 200
    data = response.json()
    assert "languages" in data
    assert "hi" in data["languages"]


def test_translate():
    response = client.post("/api/language/translate", json={
        "text": "Hello! I'm your ABDM Patient Copilot.",
        "source_language": "en",
        "target_language": "hi",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["translated_text"]


def test_list_synthetic_patients():
    response = client.get("/api/records/synthetic-patients")
    assert response.status_code == 200
    data = response.json()
    assert "patients" in data
    assert len(data["patients"]) >= 2


def test_load_synthetic_patient():
    response = client.post("/api/records/context/load-synthetic", params={"patient_id": "patient_1"})
    assert response.status_code == 200
    data = response.json()
    assert "parsed_context" in data
    assert "readable_summary" in data
    assert "Diabetes" in data["readable_summary"]


def test_explain_record():
    session_resp = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    session_id = session_resp.json()["session_id"]

    client.post("/api/records/context/load-synthetic", params={
        "session_id": session_id,
        "patient_id": "patient_1",
    })

    response = client.post("/api/records/explain", json={
        "session_id": session_id,
        "specific_term": "HbA1c",
    })
    assert response.status_code == 200
    data = response.json()
    assert "explanation" in data
    assert "HbA1c" in data["explanation"] or "glycated" in data["explanation"].lower()


def test_whatsapp_webhook_verify():
    response = client.get(
        "/api/whatsapp/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "abdm_copilot_verify_token",
            "hub.challenge": "12345",
        },
    )
    assert response.status_code == 200


def test_session_delete():
    session_resp = client.post("/api/chat/session", json={
        "abha_id": "91441234567890",
        "language": "en",
    })
    session_id = session_resp.json()["session_id"]

    response = client.delete(f"/api/chat/session/{session_id}")
    assert response.status_code == 200
    assert response.json()["status"] == "deleted"


def test_abha_verify_demo():
    response = client.post("/api/abdm/abha/verify", json={
        "abha_id": "91441234567890",
        "abha_address": "ramesh.kumar@abdm",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["verified"] is True


def test_consent_request_demo():
    response = client.post("/api/abdm/consent/request", json={
        "abha_id": "91441234567890",
        "purpose": "health-education",
    })
    assert response.status_code == 200
    data = response.json()
    assert data["consent_id"]
    assert data["status"]
