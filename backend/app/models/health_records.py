from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class ParsedCondition(BaseModel):
    name: str
    snomed_code: str = ""
    icd10_code: str = ""
    onset_date: str = ""
    status: Literal["active", "resolved", "inactive", ""] = ""
    notes: str = ""


class ParsedMedication(BaseModel):
    name: str
    generic_name: str = ""
    dose: str = ""
    frequency: str = ""
    route: str = ""
    duration: str = ""
    prescribing_doctor: str = ""
    start_date: str = ""
    notes: str = ""


class ParsedObservation(BaseModel):
    name: str
    code: str = ""
    value: str = ""
    unit: str = ""
    reference_range: str = ""
    interpretation: str = ""
    observation_date: str = ""
    category: str = ""


class ParsedProcedure(BaseModel):
    name: str
    snomed_code: str = ""
    procedure_date: str = ""
    performing_doctor: str = ""
    facility: str = ""
    notes: str = ""


class ParsedAllergy(BaseModel):
    substance: str
    severity: Literal["mild", "moderate", "severe", "fatal", ""] = ""
    reaction: str = ""
    recorded_date: str = ""


class ParsedImmunization(BaseModel):
    vaccine_name: str
    date_administered: str = ""
    dose_number: str = ""
    manufacturer: str = ""
    notes: str = ""


class ParsedVisit(BaseModel):
    facility: str = ""
    visit_type: str = ""
    visit_date: str = ""
    doctor: str = ""
    chief_complaint: str = ""
    disposition: str = ""
    notes: str = ""


class ParsedFamilyHistory(BaseModel):
    relation: str
    condition: str
    onset_age: str = ""
    status: str = ""


class ChatHealthContext(BaseModel):
    conditions: list[ParsedCondition] = Field(default_factory=list)
    medications: list[ParsedMedication] = Field(default_factory=list)
    observations: list[ParsedObservation] = Field(default_factory=list)
    procedures: list[ParsedProcedure] = Field(default_factory=list)
    allergies: list[ParsedAllergy] = Field(default_factory=list)
    immunizations: list[ParsedImmunization] = Field(default_factory=list)
    recent_visits: list[ParsedVisit] = Field(default_factory=list)
    family_history: list[ParsedFamilyHistory] = Field(default_factory=list)
    source_record_ids: list[str] = Field(default_factory=list)
    record_date: str = ""
    patient_info: dict[str, Any] = Field(default_factory=dict)

    def to_readable_text(self) -> str:
        parts: list[str] = []

        if self.conditions:
            parts.append("Health Conditions:")
            for c in self.conditions:
                status = f" ({c.status})" if c.status else ""
                parts.append(f"  - {c.name}{status}")

        if self.medications:
            parts.append("Medications:")
            for m in self.medications:
                detail = f"{m.name} {m.dose} {m.frequency}".strip()
                parts.append(f"  - {detail}")

        if self.observations:
            parts.append("Lab Results / Vitals:")
            for o in self.observations:
                ref = f" (ref: {o.reference_range})" if o.reference_range else ""
                parts.append(f"  - {o.name}: {o.value} {o.unit}{ref}")

        if self.procedures:
            parts.append("Procedures:")
            for p in self.procedures:
                parts.append(f"  - {p.name} on {p.procedure_date}")

        if self.allergies:
            parts.append("Allergies:")
            for a in self.allergies:
                parts.append(f"  - {a.substance} ({a.severity})")

        if self.immunizations:
            parts.append("Immunizations:")
            for imm in self.immunizations:
                parts.append(f"  - {imm.vaccine_name} on {imm.date_administered}")

        if self.recent_visits:
            parts.append("Recent Visits:")
            for v in self.recent_visits:
                parts.append(f"  - {v.visit_date}: {v.visit_type} at {v.facility}")

        return "\n".join(parts)

    def is_empty(self) -> bool:
        return not any([
            self.conditions,
            self.medications,
            self.observations,
            self.procedures,
            self.allergies,
            self.immunizations,
            self.recent_visits,
        ])
