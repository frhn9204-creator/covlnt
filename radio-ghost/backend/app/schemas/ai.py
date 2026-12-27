from pydantic import BaseModel
from typing import List

class AIStatusResponse(BaseModel):
    connected: bool
    models: List[str]
    selected_model: str