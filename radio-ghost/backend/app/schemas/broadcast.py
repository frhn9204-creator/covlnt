from pydantic import BaseModel
from typing import Optional, List, Dict
from enum import Enum

class StationType(str, Enum):
    LOST_FREQUENCY = "lost-frequency"
    MIDNIGHT_ARCHIVES = "midnight-archives"
    SEANCE_HOUR = "seance-hour"
    DIA_DE_LOS_MUERTOS = "dia-de-los-muertos"
    HAUNTED_TERMINAL = "haunted-terminal"

class GenerateBroadcastRequest(BaseModel):
    station_id: StationType
    era: str = "1920s"
    genre: str = "supernatural mystery"
    language: str = "English"
    duration_minutes: int = 3
    horror_intensity: int = 3
    previous_context: Optional[Dict] = None

class BroadcastResponse(BaseModel):
    id: int
    title: str
    station: StationType
    frequency: str
    script: List[Dict]
    duration: float
    genre: str
    story_state: Dict