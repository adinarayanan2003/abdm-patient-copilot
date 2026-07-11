from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app.models.health_records import (
    ChatHealthContext,
    ParsedAllergy,
    ParsedCondition,
    ParsedFamilyHistory,
    ParsedImmunization,
    ParsedMedication,
    ParsedObservation,
    ParsedProcedure,
    ParsedVisit,
)

logger = logging.getLogger(__name__)


class FHIRRecordParser:
    """Parses ABDM FHIR R4 bundles into ChatHealthContext."""

    def parse_bundle(self, bundle: dict[str, Any]) -> ChatHealthContext:
        context = ChatHealthContext()
        entries = bundle.get("entry", [])
        resources = [entry.get("resource", entry) for entry in entries if "resource" in entry]

        for resource in resources:
            resource_type = resource.get("resourceType", "")
            if resource_type == "Composition":
                self._parse_composition(resource, context)
            elif resource_type == "Patient":
                self._parse_patient(resource, context)
            elif resource_type == "Condition":
                context.conditions.append(self._parse_condition(resource))
            elif resource_type == "MedicationRequest":
                context.medications.append(self._parse_medication_request(resource))
            elif resource_type == "MedicationStatement":
                context.medications.append(self._parse_medication_statement(resource))
            elif resource_type == "Observation":
                context.observations.append(self._parse_observation(resource))
            elif resource_type == "Procedure":
                context.procedures.append(self._parse_procedure(resource))
            elif resource_type == "AllergyIntolerance":
                context.allergies.append(self._parse_allergy(resource))
            elif resource_type == "Immunization":
                context.immunizations.append(self._parse_immunization(resource))
            elif resource_type == "Encounter":
                context.recent_visits.append(self._parse_encounter(resource))
            elif resource_type == "FamilyMemberHistory":
                context.family_history.append(self._parse_family_history(resource))

        context.record_date = datetime.now(timezone.utc).isoformat()
        context.source_record_ids = [bundle.get("id", "")]
        return context

    def parse_multiple_bundles(self, bundles: list[dict[str, Any]]) -> ChatHealthContext:
        merged = ChatHealthContext()
        for bundle in bundles:
            context = self.parse_bundle(bundle)
            merged.conditions.extend(context.conditions)
            merged.medications.extend(context.medications)
            merged.observations.extend(context.observations)
            merged.procedures.extend(context.procedures)
            merged.allergies.extend(context.allergies)
            merged.immunizations.extend(context.immunizations)
            merged.recent_visits.extend(context.recent_visits)
            merged.family_history.extend(context.family_history)
            merged.source_record_ids.extend(context.source_record_ids)
        merged.record_date = datetime.now(timezone.utc).isoformat()
        return merged

    def _parse_patient(self, resource: dict[str, Any], context: ChatHealthContext) -> None:
        name_list = resource.get("name", [])
        if name_list:
            official = name_list[0]
            given = official.get("given", [])
            family = official.get("family", "")
            full_name = " ".join(given + [family]).strip()
            context.patient_info["name"] = full_name

        context.patient_info["birth_date"] = resource.get("birthDate", "")
        context.patient_info["gender"] = resource.get("gender", "")

        for identifier in resource.get("identifier", []):
            system = identifier.get("system", "")
            if "abha" in system.lower():
                context.patient_info["abha_id"] = identifier.get("value", "")

    def _parse_composition(self, resource: dict[str, Any], context: ChatHealthContext) -> None:
        pass

    def _get_coding_display(self, codeable: dict[str, Any] | None) -> str:
        if not codeable:
            return ""
        codings = codeable.get("coding", [])
        if codings:
            return codings[0].get("display", codings[0].get("code", ""))
        return codeable.get("text", "")

    def _get_snomed_code(self, codeable: dict[str, Any] | None) -> str:
        if not codeable:
            return ""
        for coding in codeable.get("coding", []):
            if "snomed" in coding.get("system", "").lower():
                return coding.get("code", "")
        codings = codeable.get("coding", [])
        return codings[0].get("code", "") if codings else ""

    def _parse_condition(self, resource: dict[str, Any]) -> ParsedCondition:
        code = resource.get("code", {})
        clinical_status = resource.get("clinicalStatus", {})
        onset = resource.get("onsetDateTime", resource.get("onsetString", ""))
        status_value = self._get_coding_display(clinical_status).lower()
        valid_statuses = {"active", "resolved", "inactive"}
        if status_value not in valid_statuses:
            status_value = "active" if status_value else ""

        return ParsedCondition(
            name=self._get_coding_display(code),
            snomed_code=self._get_snomed_code(code),
            icd10_code="",
            onset_date=onset if isinstance(onset, str) else "",
            status=status_value,  # type: ignore[arg-type]
            notes=resource.get("note", [{}])[0].get("text", "") if resource.get("note") else "",
        )

    def _parse_medication_request(self, resource: dict[str, Any]) -> ParsedMedication:
        med_ref = resource.get("medicationCodeableConcept", resource.get("medicationReference", {}))
        dosage = resource.get("dosageInstruction", [{}])
        dose_info = dosage[0] if dosage else {}
        return ParsedMedication(
            name=self._get_coding_display(med_ref) if isinstance(med_ref, dict) else str(med_ref),
            generic_name="",
            dose=f"{dose_info.get('doseQuantity', {}).get('value', '')} {dose_info.get('doseQuantity', {}).get('unit', '')}".strip(),
            frequency=dose_info.get("timing", {}).get("code", {}).get("text", ""),
            route=self._get_coding_display(dose_info.get("route")),
            duration=f"{dose_info.get('timing', {}).get('repeat', {}).get('duration', '')} {dose_info.get('timing', {}).get('repeat', {}).get('durationUnit', '')}".strip(),
            notes="",
        )

    def _parse_medication_statement(self, resource: dict[str, Any]) -> ParsedMedication:
        med_ref = resource.get("medicationCodeableConcept", resource.get("medicationReference", {}))
        return ParsedMedication(
            name=self._get_coding_display(med_ref) if isinstance(med_ref, dict) else str(med_ref),
            dose=resource.get("dosage", [{}])[0].get("text", "") if resource.get("dosage") else "",
            frequency="",
            notes=resource.get("note", [{}])[0].get("text", "") if resource.get("note") else "",
        )

    def _parse_observation(self, resource: dict[str, Any]) -> ParsedObservation:
        code = resource.get("code", {})
        value_obj = resource.get("valueQuantity", resource.get("valueString", resource.get("valueCodeableConcept", {})))
        ref_range = resource.get("referenceRange", [{}])
        ref_text = ""
        if ref_range:
            low = ref_range[0].get("low", {}).get("value", "")
            high = ref_range[0].get("high", {}).get("value", "")
            ref_text = f"{low}-{high}" if low and high else ""

        if isinstance(value_obj, dict):
            value = str(value_obj.get("value", ""))
            unit = value_obj.get("unit", "")
        else:
            value = str(value_obj)
            unit = ""

        return ParsedObservation(
            name=self._get_coding_display(code),
            code=self._get_snomed_code(code),
            value=value,
            unit=unit,
            reference_range=ref_text,
            interpretation=self._extract_interpretation(resource),
            observation_date=resource.get("effectiveDateTime", ""),
            category=code.get("coding", [{}])[0].get("code", ""),
        )

    def _extract_interpretation(self, resource: dict[str, Any]) -> str:
        for interp in resource.get("interpretation", []):
            return interp.get("coding", [{}])[0].get("display", interp.get("coding", [{}])[0].get("code", ""))
        return ""

    def _parse_procedure(self, resource: dict[str, Any]) -> ParsedProcedure:
        code = resource.get("code", {})
        return ParsedProcedure(
            name=self._get_coding_display(code),
            snomed_code=self._get_snomed_code(code),
            procedure_date=resource.get("performedDateTime", resource.get("performedString", "")),
            notes=resource.get("note", [{}])[0].get("text", "") if resource.get("note") else "",
        )

    def _parse_allergy(self, resource: dict[str, Any]) -> ParsedAllergy:
        code = resource.get("code", {})
        severity_map = {"mild": "mild", "moderate": "moderate", "severe": "severe", "fatal": "fatal"}
        severity_str = resource.get("criticality", "mild").lower()
        return ParsedAllergy(
            substance=self._get_coding_display(code),
            severity=severity_map.get(severity_str, "mild"),  # type: ignore[arg-type]
            reaction=", ".join(
                r.get("manifestation", [{}])[0].get("text", "") for r in resource.get("reaction", [])
            ),
            recorded_date=resource.get("recordedDate", ""),
        )

    def _parse_immunization(self, resource: dict[str, Any]) -> ParsedImmunization:
        vaccine = resource.get("vaccineCode", {})
        return ParsedImmunization(
            vaccine_name=self._get_coding_display(vaccine),
            date_administered=resource.get("occurrenceDateTime", resource.get("occurrenceString", "")),
            dose_number=str(resource.get("protocolApplied", [{}])[0].get("doseNumberPositiveInt", "")),
            manufacturer=resource.get("manufacturer", {}).get("display", ""),
        )

    def _parse_encounter(self, resource: dict[str, Any]) -> ParsedVisit:
        visit_type = resource.get("type", [{}])
        location = resource.get("location", [{}])
        facility_name = ""
        if location:
            loc_ref = location[0].get("location", {})
            facility_name = loc_ref.get("display", "")

        period = resource.get("period", {})
        return ParsedVisit(
            facility=facility_name,
            visit_type=self._get_coding_display(visit_type[0]) if visit_type else "",
            visit_date=period.get("start", ""),
            doctor=self._resolve_practitioner(resource),
            chief_complaint=self._resolve_reason(resource),
            disposition=self._get_coding_display(resource.get("hospitalization", {}).get("dischargeDisposition")),
        )

    def _resolve_practitioner(self, resource: dict[str, Any]) -> str:
        for participant in resource.get("participant", []):
            if participant.get("individual", {}).get("display"):
                return participant["individual"]["display"]
        return ""

    def _resolve_reason(self, resource: dict[str, Any]) -> str:
        reasons = resource.get("reasonCode", resource.get("reasonReference", []))
        if isinstance(reasons, list) and reasons:
            return self._get_coding_display(reasons[0]) if isinstance(reasons[0], dict) else str(reasons[0])
        return ""

    def _parse_family_history(self, resource: dict[str, Any]) -> ParsedFamilyHistory:
        condition_list = resource.get("condition", [{}])
        return ParsedFamilyHistory(
            relation=resource.get("relationship", {}).get("coding", [{}])[0].get("display", ""),
            condition=condition_list[0].get("code", {}).get("coding", [{}])[0].get("display", ""),
            onset_age=str(condition_list[0].get("onsetAge", {}).get("value", "")),
            status=condition_list[0].get("outcome", {}).get("coding", [{}])[0].get("display", ""),
        )
