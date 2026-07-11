from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from app.config import Settings, get_settings
from app.models.abdm import ABDMConsent
from app.models.schemas import (
    ABHAVerifyRequest,
    ABHAVerifyResponse,
    ConsentRequest,
    ConsentResponse,
    HealthRecordQuery,
    HealthRecordResponse,
)
from app.services.abdm.client import ABDMClient
from app.services.abdm.consent import ConsentManager
from app.services.abdm.fhir_parser import FHIRRecordParser
from app.services.session_store import SessionStore
from app.services.audit import AuditLogger

router = APIRouter(prefix="/abdm")


def get_abdm_client(settings: Settings = Depends(get_settings)) -> ABDMClient:
    return ABDMClient(settings)


def get_consent_manager(
    settings: Settings = Depends(get_settings),
    client: ABDMClient = Depends(get_abdm_client),
) -> ConsentManager:
    return ConsentManager(settings, client)


def get_fhir_parser() -> FHIRRecordParser:
    return FHIRRecordParser()


def get_session_store(settings: Settings = Depends(get_settings)) -> SessionStore:
    return SessionStore(settings)


@router.post("/abha/verify", response_model=ABHAVerifyResponse)
async def verify_abha(
    request: ABHAVerifyRequest,
    client: ABDMClient = Depends(get_abdm_client),
):
    result = await client.verify_abha(request.abha_id, request.otp)
    return ABHAVerifyResponse(
        verified=result.get("verified", True),
        abha_id=request.abha_id,
        abha_address=result.get("abha_address", request.abha_address),
        name=result.get("name"),
        message=result.get("message", "ABHA ID verified successfully"),
    )


@router.post("/consent/request", response_model=ConsentResponse)
async def request_consent(
    request: ConsentRequest,
    consent_manager: ConsentManager = Depends(get_consent_manager),
):
    consent = await consent_manager.request_consent(
        abha_id=request.abha_id,
        purpose=request.purpose,
        date_range_days=request.date_range_days,
    )
    AuditLogger.log(
        consent.id,
        "consent_requested",
        f"ABHA: {request.abha_id}, Purpose: {request.purpose}",
    )
    return ConsentResponse(
        consent_id=consent.id,
        status=consent.status.value,
        message=f"Consent {consent.status.value}",
    )


@router.get("/consent/status/{consent_id}")
async def consent_status(
    consent_id: str,
    consent_manager: ConsentManager = Depends(get_consent_manager),
):
    status = await consent_manager.check_status(consent_id)
    return {"consent_id": consent_id, "status": status.value}


@router.post("/consent/revoke/{consent_id}")
async def revoke_consent(
    consent_id: str,
    consent_manager: ConsentManager = Depends(get_consent_manager),
):
    revoked = await consent_manager.revoke_consent(consent_id)
    AuditLogger.log(consent_id, "consent_revoked", "Consent revoked by patient")
    return {"consent_id": consent_id, "revoked": revoked}


@router.post("/records/fetch", response_model=HealthRecordResponse)
async def fetch_records(
    request: HealthRecordQuery,
    client: ABDMClient = Depends(get_abdm_client),
    parser: FHIRRecordParser = Depends(get_fhir_parser),
    store: SessionStore = Depends(get_session_store),
):
    bundles = await client.fetch_all_records(request.consent_id)
    if not bundles:
        return HealthRecordResponse(
            records_found=0,
            message="No health records found. In demo mode, please load synthetic records.",
        )

    context = parser.parse_multiple_bundles(bundles)

    AuditLogger.log(request.consent_id, "records_fetched", f"Fetched {len(bundles)} bundles")

    return HealthRecordResponse(
        records_found=len(bundles),
        records=bundles,
        parsed_context=context.model_dump(),
        message=f"Successfully fetched {len(bundles)} health records",
    )
