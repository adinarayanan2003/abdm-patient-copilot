from __future__ import annotations

from enum import StrEnum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class ConsentStatus(StrEnum):
    requested = "requested"
    granted = "granted"
    denied = "denied"
    expired = "expired"
    revoked = "revoked"


class ABHAPatient(BaseModel):
    abha_id: str = ""
    abha_address: str = ""
    name: str = ""
    age: int | None = None
    gender: Literal["M", "F", "O", ""] = ""
    preferred_language: str = "en"
    consent_active: bool = False
    linked_hip_ids: list[str] = Field(default_factory=list)
    contact_phone: str = ""
    contact_whatsapp: str = ""


class ABDMConsent(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    abha_id: str
    hip_id: str = ""
    hiu_id: str = ""
    purpose: str = "health-education"
    care_contexts: list[str] = Field(default_factory=list)
    date_range_from: str = ""
    date_range_to: str = ""
    status: ConsentStatus = ConsentStatus.requested
    requested_at: str = ""
    granted_at: str = ""
    expires_at: str = ""


class HealthRecordReference(BaseModel):
    record_id: str
    record_type: str
    title: str
    date: str = ""
    hip_name: str = ""
    care_context: str = ""
    consent_id: str = ""


class ABDMErrorResponse(BaseModel):
    error_code: str
    error_message: str
    details: dict[str, Any] = Field(default_factory=dict)
