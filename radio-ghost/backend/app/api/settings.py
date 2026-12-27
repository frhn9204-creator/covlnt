from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/settings", tags=["settings"])

class Settings(BaseModel):
    ollama_url: str = "http://localhost:11434"
    selected_model: str = "gemma3:4b"
    tts_voice: str = "default"
    playback_speed: float = 1.0
    narration_volume: int = 100
    ambient_volume: int = 50
    static_intensity: int = 30
    dark_mode: bool = True
    reduced_motion: bool = False

# In a real implementation, this would be stored in a database
current_settings = Settings()

@router.get("/", response_model=Settings)
async def get_settings():
    return current_settings

@router.put("/", response_model=Settings)
async def update_settings(settings: Settings):
    global current_settings
    current_settings = settings
    return current_settings