from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from app.config import Settings
from app.models.abdm import ABDMConsent, ConsentStatus
from app.services.abdm.client import ABDMClient

logger = logging.getLogger(__name__)


class ConsentManager:
    """Manages the ABDM consent lifecycle: request, check, revoke."""

    def __init__(self, settings: Settings, client: ABDMClient):
        self.settings = settings
        self.client = client
        self._consents: dict[str, ABDMConsent] = {}

    async def request_consent(
        self,
        abha_id: str,
        purpose: str = "health-education",
        date_range_days: int = 365,
    ) -> ABDMConsent:
        now = datetime.now(timezone.utc)
        consent = ABDMConsent(
            abha_id=abha_id,
            hiu_id="patient-copilot",
            purpose=purpose,
            date_range_from=now.isoformat(),
            date_range_to=(now + timedelta(days=date_range_days)).isoformat(),
            status=ConsentStatus.requested,
            requested_at=now.isoformat(),
            expires_at=(now + timedelta(days=date_range_days)).isoformat(),
        )

        if self.settings.demo_mode:
            consent.status = ConsentStatus.granted
            consent.granted_at = now.isoformat()

        consent = await self.client.request_consent(consent)
        self._consents[consent.id] = consent
        return consent

    async def check_status(self, consent_id: str) -> ConsentStatus:
        if consent_id in self._consents:
            cached = self._consents[consent_id]
            if cached.status in (ConsentStatus.granted, ConsentStatus.denied, ConsentStatus.expired):
                return cached.status

        status = await self.client.check_consent_status(consent_id)
        if consent_id in self._consents:
            self._consents[consent_id].status = status
        return status

    async def revoke_consent(self, consent_id: str) -> bool:
        if consent_id in self._consents:
            self._consents[consent_id].status = ConsentStatus.revoked
        return True

    def is_valid(self, consent_id: str) -> bool:
        if consent_id not in self._consents:
            return False
        consent = self._consents[consent_id]
        if consent.status != ConsentStatus.granted:
            return False
        if consent.expires_at:
            try:
                expiry = datetime.fromisoformat(consent.expires_at.replace("Z", "+00:00"))
                if datetime.now(timezone.utc) > expiry:
                    return False
            except (ValueError, TypeError):
                pass
        return True
