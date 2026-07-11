from fastapi import APIRouter, Depends

from app.config import Settings, get_settings
from app.models.schemas import (
    STTRequest,
    STTResponse,
    TranslateRequest,
    TranslateResponse,
    TTSRequest,
    TTSResponse,
)
from app.services.language.pipeline import LanguagePipeline
from app.services.language.translation import INDIAN_LANGUAGES

router = APIRouter(prefix="/language")


def get_language_pipeline(settings: Settings = Depends(get_settings)) -> LanguagePipeline:
    return LanguagePipeline(settings)


@router.get("/languages")
def list_languages():
    return {"languages": INDIAN_LANGUAGES}


@router.post("/translate", response_model=TranslateResponse)
def translate(
    request: TranslateRequest,
    pipeline: LanguagePipeline = Depends(get_language_pipeline),
):
    result = pipeline.translate(
        text=request.text,
        source_language=request.source_language,
        target_language=request.target_language,
    )
    return TranslateResponse(
        translated_text=result["translated_text"],
        source_language=result["source_language"],
        target_language=result["target_language"],
        source=result.get("source", "service"),
    )


@router.post("/tts", response_model=TTSResponse)
def text_to_speech(
    request: TTSRequest,
    pipeline: LanguagePipeline = Depends(get_language_pipeline),
):
    result = pipeline.text_to_speech(
        text=request.text,
        language=request.language,
        gender=request.gender,
    )
    return TTSResponse(
        audio_base64=result.get("audio_base64", ""),
        format=result.get("format", "wav"),
        language=result["language"],
        source=result.get("source", "service"),
    )


@router.post("/stt", response_model=STTResponse)
def speech_to_text(
    request: STTRequest,
    pipeline: LanguagePipeline = Depends(get_language_pipeline),
):
    result = pipeline.speech_to_text(
        audio_base64=request.audio_base64,
        audio_format=request.audio_format,
        source_language=request.source_language,
    )
    return STTResponse(
        text=result.get("text", ""),
        language=result.get("language", request.source_language),
        confidence=result.get("confidence", 0.0),
        source=result.get("source", "service"),
    )
