import httpx
import json
import os
from typing import Optional, Dict, List
from app.schemas.broadcast import GenerateBroadcastRequest
from fastapi import HTTPException

# OpenAI-compatible provider (zai-free - fast, reliable, part of the fleet)
API_BASE = os.environ.get("AI_API_BASE", "https://api.z.ai/api/paas/v4")
API_KEY = os.environ.get("AI_API_KEY", "")
MODEL = os.environ.get("AI_MODEL", "glm-4.5-flash")

class AIService:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=120)

    async def check_connection(self) -> bool:
        try:
            r = await self.client.post(
                f"{API_BASE}/chat/completions",
                headers=self._headers(),
                json={"model": MODEL, "messages": [{"role": "user", "content": "Say OK"}], "max_tokens": 5},
            )
            return r.status_code == 200
        except Exception:
            return False

    def _headers(self):
        return {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}

    async def get_models(self) -> List[str]:
        return [MODEL, "glm-4.7-flash", "glm-5.3-flash"]

    async def generate_broadcast(self, request: GenerateBroadcastRequest) -> Dict:
        system_prompt = self._get_station_prompt(request.station_id)
        prompt = f"""Generate a short radio broadcast script for the {request.station_id} station.
Era: {request.era} | Genre: {request.genre} | Intensity: {request.horror_intensity}/5

Output STRICT JSON only (no markdown fences, no explanation):
{{"title": "...", "station": "{request.station_id}", "frequency": "X.XX FM", "segments": [{{"id": 1, "narration": "...", "speaker": "host", "emotion": "mysterious", "audio_effect": "static", "duration_estimate": 12.0}}], "story_state": {{}}}}"""

        try:
            r = await self.client.post(
                f"{API_BASE}/chat/completions",
                headers=self._headers(),
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt},
                    ],
                    "max_tokens": 3000,
                    "temperature": 0.9,
                },
            )
            content = ""
            if r.status_code == 200:
                content = r.json().get("choices", [{}])[0].get("message", {}).get("content", "")
            content = content.strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[-1]
            if content.endswith("```"):
                content = content.rsplit("```", 1)[0]
            start = content.find("{")
            end = content.rfind("}") + 1
            if start >= 0 and end > start:
                parsed = json.loads(content[start:end])
                if parsed.get("segments"):
                    if "title" not in parsed:
                        parsed["title"] = self._get_station_name(request.station_id) + " Broadcast"
                    parsed.setdefault("station", request.station_id)
                    parsed.setdefault("frequency", self._get_station_frequency(request.station_id))
                    return parsed
            return self._create_fallback_broadcast(request)
        except Exception:
            return self._create_fallback_broadcast(request)

    def _get_station_prompt(self, station_id: str) -> str:
        prompts = {
            "lost-frequency": "You are the host of a radio station broadcasting from a town that vanished in 1947. The signal still reaches radios tonight.",
            "midnight-archives": "You are an archivist playing recordings that nobody remembers making. Each tape reveals something that shouldn't exist.",
            "seance-hour": "You are a medium hosting a live call-in show where the dead phone in. The board lights up but nobody is there.",
            "dia-de-los-muertos": "You are hosting a warm, bittersweet Day of the Dead broadcast where families receive messages from those who've passed.",
            "haunted-terminal": "You are the ghost of an abandoned computer system, broadcasting from a terminal that hasn't been powered on in decades.",
        }
        return prompts.get(station_id, prompts["haunted-terminal"])

    def _get_station_frequency(self, station_id: str) -> str:
        freqs = {"lost-frequency": "104.7 FM", "midnight-archives": "88.3 AM", "seance-hour": "66.6 FM", "dia-de-los-muertos": "91.3 FM", "haunted-terminal": "404 AM"}
        return freqs.get(station_id, "00.0 FM")

    def _get_station_name(self, station_id: str) -> str:
        names = {"lost-frequency": "The Lost Frequency", "midnight-archives": "The Midnight Archives", "seance-hour": "The S\u00e9ance Hour", "dia-de-los-muertos": "D\u00eda de los Muertos Radio", "haunted-terminal": "The Haunted Terminal"}
        return names.get(station_id, station_id)

    def _create_fallback_broadcast(self, request: GenerateBroadcastRequest) -> Dict:
        name = self._get_station_name(request.station_id)
        return {
            "title": f"{name} \u2014 {request.era} Broadcast",
            "station": request.station_id,
            "frequency": self._get_station_frequency(request.station_id),
            "segments": [
                {"id": 1, "narration": f"Good evening, dear listener. This is {name}, broadcasting from the shadows. Tonight's tale comes from the {request.era} \u2014 a {request.genre} you won't soon forget.", "speaker": "host", "emotion": "mysterious", "audio_effect": "static", "duration_estimate": 15.0},
                {"id": 2, "narration": "Our story begins in a forgotten place, where the veil between worlds grows thin. The air hangs heavy. Something is listening back through the static.", "speaker": "host", "emotion": "foreboding", "audio_effect": "ambience", "duration_estimate": 12.0},
                {"id": 3, "narration": "Stay with us, dear listener. After these messages from sponsors who no longer exist... we return with the conclusion.", "speaker": "host", "emotion": "eerie calm", "audio_effect": "fade", "duration_estimate": 10.0},
            ],
            "story_state": {"era": request.era, "genre": request.genre},
        }
