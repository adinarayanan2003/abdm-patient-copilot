from __future__ import annotations

import json
import os

from app.services.abdm.fhir_parser import FHIRRecordParser

SYNTHETIC_DIR = os.path.join(os.path.dirname(__file__), "..", "app", "data", "synthetic_patients")


def test_fhir_parser_patient_1():
    parser = FHIRRecordParser()
    path = os.path.join(SYNTHETIC_DIR, "patient_1.json")
    with open(path) as f:
        bundle = json.load(f)

    context = parser.parse_bundle(bundle)

    assert context is not None
    assert len(context.conditions) >= 1
    assert any(c.name == "Type 2 Diabetes Mellitus" for c in context.conditions)
    assert any("Hypertension" in c.name or "hypertension" in c.name.lower() for c in context.conditions)
    assert len(context.medications) >= 3
    assert any("Metformin" in m.name for m in context.medications)
    assert any("Amlodipine" in m.name for m in context.medications)
    assert len(context.observations) >= 4
    assert any(o.name == "HbA1c" or "hemoglobin a1c" in o.name.lower() or "hba1c" in o.name.lower() for o in context.observations)
    assert len(context.allergies) >= 1
    assert any(a.substance == "Penicillin" or "penicillin" in a.substance.lower() for a in context.allergies)
    assert len(context.family_history) >= 2

    readable = context.to_readable_text()
    assert "Diabetes" in readable
    assert "Metformin" in readable
    assert "A1c" in readable


def test_fhir_parser_patient_2():
    parser = FHIRRecordParser()
    path = os.path.join(SYNTHETIC_DIR, "patient_2.json")
    with open(path) as f:
        bundle = json.load(f)

    context = parser.parse_bundle(bundle)

    assert context is not None
    assert len(context.procedures) >= 1
    assert any("Cesarean" in p.name for p in context.procedures)
    assert len(context.medications) >= 3
    assert any("Paracetamol" in m.name for m in context.medications)
    assert len(context.immunizations) >= 1
    assert "Tetanus" in context.immunizations[0].vaccine_name
    assert context.patient_info.get("name") == "Priya Patel"

    readable = context.to_readable_text()
    assert "Cesarean" in readable


def test_fhir_parser_empty():
    parser = FHIRRecordParser()
    context = parser.parse_bundle({"resourceType": "Bundle", "entry": []})
    assert context.is_empty()


def test_fhir_parser_multiple():
    parser = FHIRRecordParser()
    path1 = os.path.join(SYNTHETIC_DIR, "patient_1.json")
    path2 = os.path.join(SYNTHETIC_DIR, "patient_2.json")

    with open(path1) as f:
        bundle1 = json.load(f)
    with open(path2) as f:
        bundle2 = json.load(f)

    merged = parser.parse_multiple_bundles([bundle1, bundle2])
    assert len(merged.conditions) >= 3
    assert len(merged.medications) >= 6
