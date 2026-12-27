from fastapi import APIRouter, Depends
from app.services.ai_service import AIService
from app.schemas.ai import AIStatusResponse

router = APIRouter(prefix="/ai", tags=["ai"])

@router.get("/status", response_model=AIStatusResponse)
async def get_ai_status():
    ai_service = AIService()
    connected = await ai_service.check_connection()
    models = await ai_service.get_models()
    return {
        "connected": connected,
        "models": models,
        "selected_model": "gemma3:4b"
    }

@router.get("/models")
async def get_models():
    ai_service = AIService()
    models = await ai_service.get_models()
    return {"models": models}