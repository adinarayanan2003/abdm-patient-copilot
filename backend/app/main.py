from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes.api import router

settings = get_settings()

local_frontend_origins = {
    settings.frontend_origin,
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:3002",
    "http://127.0.0.1:3002",
    "http://localhost:3003",
    "http://127.0.0.1:3003",
}

app = FastAPI(
    title="ABDM Patient Copilot",
    version="0.1.0",
    description="Open-source conversational AI that explains ABDM-linked health records in Indian languages.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(origin for origin in local_frontend_origins if origin),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
