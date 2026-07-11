from fastapi import APIRouter

from app.routes.chat import router as chat_router
from app.routes.abdm import router as abdm_router
from app.routes.records import router as records_router
from app.routes.language import router as language_router
from app.routes.whatsapp import router as whatsapp_router

router = APIRouter(prefix="/api")

router.include_router(chat_router, tags=["chat"])
router.include_router(abdm_router, tags=["abdm"])
router.include_router(records_router, tags=["records"])
router.include_router(language_router, tags=["language"])
router.include_router(whatsapp_router, tags=["whatsapp"])
