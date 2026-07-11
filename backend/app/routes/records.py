from __future__ import annotations

import json
import os

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.models.schemas import (
    ExplainRecordRequest,
    ExplainRecordResponse,
    ExplainedTerm,
    HealthRecordQuery,
    HealthRecordResponse,
)
from app.services.abdm.fhir_parser import FHIRRecordParser
from app.services.session_store import SessionStore
from app.services.audit import AuditLogger

router = APIRouter(prefix="/records")


def get_session_store(settings: Settings = Depends(get_settings)) -> SessionStore:
    return SessionStore(settings)


def get_fhir_parser() -> FHIRRecordParser:
    return FHIRRecordParser()


SYNTHETIC_PATIENTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_patients")


@router.get("/context/{session_id}")
def get_health_context(
    session_id: str,
    store: SessionStore = Depends(get_session_store),
):
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "session_id": session_id,
        "active_context": session.active_context,
        "consent_valid": session.consent_valid,
    }


@router.post("/context/load-synthetic")
def load_synthetic_context(
    session_id: str = "",
    patient_id: str = "patient_1",
    store: SessionStore = Depends(get_session_store),
    parser: FHIRRecordParser = Depends(get_fhir_parser),
):
    patient_file = os.path.join(SYNTHETIC_PATIENTS_DIR, f"{patient_id}.json")
    if not os.path.exists(patient_file):
        raise HTTPException(status_code=404, detail=f"Synthetic patient {patient_id} not found")

    with open(patient_file) as f:
        bundle = json.load(f)

    context = parser.parse_bundle(bundle)

    if session_id:
        session = store.get(session_id)
        if session:
            session.active_context = context.model_dump()
            session.consent_valid = True
            store.update(session)

    return {
        "patient_id": patient_id,
        "session_id": session_id,
        "parsed_context": context.model_dump(),
        "readable_summary": context.to_readable_text(),
    }


@router.get("/synthetic-patients")
def list_synthetic_patients():
    if not os.path.exists(SYNTHETIC_PATIENTS_DIR):
        return {"patients": [], "message": "No synthetic patients found"}
    patients = []
    for filename in sorted(os.listdir(SYNTHETIC_PATIENTS_DIR)):
        if filename.endswith(".json"):
            try:
                with open(os.path.join(SYNTHETIC_PATIENTS_DIR, filename)) as f:
                    data = json.load(f)
                patient_id = filename.replace(".json", "")
                name = ""
                for entry in data.get("entry", []):
                    resource = entry.get("resource", {})
                    if resource.get("resourceType") == "Patient":
                        names = resource.get("name", [])
                        if names:
                            given = " ".join(names[0].get("given", []))
                            family = names[0].get("family", "")
                            name = f"{given} {family}".strip()
                        break
                patients.append({"id": patient_id, "name": name or patient_id})
            except Exception:
                pass
    return {"patients": patients}


@router.post("/explain", response_model=ExplainRecordResponse)
def explain_record(
    request: ExplainRecordRequest,
    store: SessionStore = Depends(get_session_store),
):
    session = store.get(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if not session.active_context:
        return ExplainRecordResponse(
            session_id=request.session_id,
            record_reference=request.record_reference,
            explanation="No health records loaded. Please link your ABHA ID or load synthetic records first.",
            language=session.language,
            safety_passed=True,
        )

    from app.models.health_records import ChatHealthContext
    context = ChatHealthContext.model_validate(session.active_context)

    if request.specific_term:
        explanation = _explain_medical_term(request.specific_term, context, session.language)
        terms = [
            ExplainedTerm(
                term=request.specific_term,
                explanation=explanation,
                source="medical_knowledge_base",
            )
        ]
    else:
        explanation = context.to_readable_text()
        terms = []

    disclaimer = "This information is for educational purposes only. Please consult your doctor for medical advice."

    AuditLogger.log(session.id, "record_explained", f"Explained: {request.record_reference or request.specific_term}")

    return ExplainRecordResponse(
        session_id=request.session_id,
        record_reference=request.record_reference,
        explanation=f"{explanation}\n\n{disclaimer}",
        terms_explained=terms,
        language=session.language,
        safety_passed=True,
    )


def _explain_medical_term(term: str, context: "ChatHealthContext", language: str) -> str:
    term_lower = term.lower().strip()

    explanations: dict[str, str] = {
        "hba1c": "HbA1c (Glycated Hemoglobin) is a blood test that shows your average blood sugar levels over the past 2-3 months. Normal range is typically below 5.7%. A value between 5.7% and 6.4% indicates prediabetes. A value of 6.5% or higher indicates diabetes. Your doctor uses this to understand how well your diabetes is being managed.",
        "bmi": "BMI (Body Mass Index) measures body fat based on your height and weight. Normal range is 18.5-24.9. Overweight is 25-29.9. Obese is 30 and above.",
        "blood pressure": "Blood pressure measures the force of blood against your artery walls. It is shown as two numbers - systolic (top) over diastolic (bottom). Normal is around 120/80 mmHg. High blood pressure (hypertension) is 140/90 or higher.",
        "ldl": "LDL (Low-Density Lipoprotein) is often called 'bad cholesterol'. It can build up in your artery walls and increase the risk of heart disease. Optimal level is below 100 mg/dL.",
        "hdl": "HDL (High-Density Lipoprotein) is often called 'good cholesterol'. It helps remove other forms of cholesterol from your bloodstream. Higher levels are better - 60 mg/dL or above is protective.",
    }

    for key, explanation in explanations.items():
        if key in term_lower:
            return explanation

    for condition in context.conditions:
        if term_lower in condition.name.lower():
            return f"'{condition.name}' is a health condition recorded in your medical history. Status: {condition.status or 'active'}. Please discuss the details with your doctor."

    for med in context.medications:
        if term_lower in med.name.lower():
            return f"'{med.name}' is a medication prescribed to you. Dosage: {med.dose}. Frequency: {med.frequency}. Please follow your doctor's prescription and do not change your medication without consulting them."

    return f"I don't have specific information about '{term}'. Please ask your doctor for a detailed explanation."
