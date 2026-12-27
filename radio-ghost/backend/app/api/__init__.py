from fastapi import APIRouter
from app.api.broadcast import router as broadcast_router
from app.api.ai import router as ai_router
from app.api.settings import router as settings_router

router = APIRouter()

router.include_router(ai_router)
router.include_router(broadcast_router)
router.include_router(settings_router)