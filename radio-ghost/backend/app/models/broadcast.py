from sqlmodel import SQLModel, Field, Column, JSON
from typing import Optional, List, Dict
from datetime import datetime, timezone
from enum import Enum

class StationType(str, Enum):
    LOST_FREQUENCY = "lost-frequency"
    MIDNIGHT_ARCHIVES = "midnight-archives"
    SEANCE_HOUR = "seance-hour"
    DIA_DE_LOS_MUERTOS = "dia-de-los-muertos"
    HAUNTED_TERMINAL = "haunted-terminal"

class Broadcast(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    station: StationType
    frequency: str
    script: List[Dict] = Field(default=[], sa_type=JSON)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration: float = 0.0
    genre: str = ""
    completed: bool = False
    audio_file: Optional[str] = None
    story_state: Dict = Field(default={}, sa_type=JSON)