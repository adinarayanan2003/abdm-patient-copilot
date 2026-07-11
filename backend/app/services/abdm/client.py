from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from app.config import Settings
from app.models.abdm import ABDMConsent, ConsentStatus, HealthRecordReference

logger = logging.getLogger(__name__)


class ABDMClient:
    """Client for ABDM sandbox APIs (HIE Gateway, ABHA, Consent, Records)."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.abdm_sandbox_base_url.rstrip("/")
        self.client_id = settings.abdm_gateway_client_id
        self.client_secret = settings.abdm_gateway_client_secret
        self._token: str | None = None

    @property
    def ready(self) -> bool:
        return bool(self.client_id and self.client_secret)

    async def _authenticate(self) -> str:
        if self._token:
            return self._token
        if not self.ready:
            return ""
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self.base_url}/gateway/v1/sessions",
                json={"clientId": self.client_id, "clientSecret": self.client_secret},
            )
            data = resp.json()
            self._token = data.get("accessToken", data.get("token", ""))
            return self._token

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        token = await self._authenticate()
        headers = kwargs.pop("headers", {})
        if token:
            headers["Authorization"] = f"Bearer {token}"
        headers.setdefault("Content-Type", "application/json")
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            resp.raise_for_status()
            return resp.json()

    async def verify_abha(self, abha_id: str, otp: str = "") -> dict[str, Any]:
        """Verify an ABHA ID. In demo mode, returns mock data."""
        if self.settings.demo_mode or not self.ready:
            return {"abha_id": abha_id, "verified": True, "name": None, "message": "Demo verification"}
        return await self._request("POST", "/gateway/v1/abha/verify", json={"abhaId": abha_id, "otp": otp})

    async def discover_patient_records(self, abha_id: str) -> list[HealthRecordReference]:
        """Discover linked health records for a patient."""
        if self.settings.demo_mode or not self.ready:
            return []
        result = await self._request("POST", "/gateway/v1/patients/discover", json={"abhaId": abha_id})
        records: list[HealthRecordReference] = []
        for rec in result.get("records", []):
            records.append(HealthRecordReference(**rec))
        return records

    async def request_consent(self, consent: ABDMCONSENT) -> ABDMCONSENT:
        """Request patient consent for health record access."""
        if self.settings.demo_mode or not self.ready:
            consent.status = ConsentStatus.granted
            return consent
        result = await self._request("POST", "/gateway/v1/consents/init", json=consent.model_dump())
        consent.id = result.get("consentId", consent.id)
        consent.status = ConsentStatus(result.get("status", "requested"))
        return consent

    async def check_consent_status(self, consent_id: str) -> ConsentStatus:
        """Check the status of a consent request."""
        if self.settings.demo_mode or not self.ready:
            return ConsentStatus.granted
        result = await self._request("GET", f"/gateway/v1/consents/{consent_id}/status")
        return ConsentStatus(result.get("status", "requested"))

    async def fetch_health_record(self, consent_id: str, care_context: str = "") -> dict[str, Any]:
        """Fetch a FHIR health record bundle using consent."""
        if self.settings.demo_mode or not self.ready:
            return {}
        result = await self._request(
            "POST",
            "/gateway/v1/health-records/fetch",
            json={"consentId": consent_id, "careContext": care_context},
        )
        return result.get("fhirBundle", result)

    async def fetch_all_records(self, consent_id: str) -> list[dict[str, Any]]:
        """Fetch all linked health records for a consent."""
        if self.settings.demo_mode or not self.ready:
            return []
        result = await self._request(
            "POST",
            "/gateway/v1/health-records/fetch-all",
            json={"consentId": consent_id},
        )
        bundles = result.get("fhirBundles", result.get("records", []))
        if isinstance(bundles, list):
            return bundles
        return [bundles]
