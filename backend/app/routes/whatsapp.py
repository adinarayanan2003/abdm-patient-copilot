from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request

from app.config import Settings, get_settings
from app.services.whatsapp.bridge import WhatsAppBridge
from app.services.audit import AuditLogger

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/whatsapp")


def get_bridge(settings: Settings = Depends(get_settings)) -> WhatsAppBridge:
    return WhatsAppBridge(settings)


@router.get("/webhook")
def verify_webhook(request: Request, settings: Settings = Depends(get_settings)):
    params = request.query_params
    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        if challenge and challenge.isdigit():
            return int(challenge)
        return {"status": "ok", "challenge": challenge}

    raise HTTPException(status_code=403, detail="Verification failed")


@router.post("/webhook")
async def whatsapp_webhook(
    request: Request,
    bridge: WhatsAppBridge = Depends(get_bridge),
):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON")

    result = await bridge.handle_webhook(body)
    AuditLogger.log("whatsapp", "webhook_processed", f"Processed {result.get('processed', 0)} messages")
    return result
