from fastapi import APIRouter, Depends, HTTPException
from typing import List
from sqlmodel import Session, select
from app.models.broadcast import Broadcast
from app.schemas.broadcast import GenerateBroadcastRequest, BroadcastResponse
from app.services.ai_service import AIService
from app.database import get_session

router = APIRouter(prefix="/broadcast", tags=["broadcast"])

@router.post("/generate", response_model=BroadcastResponse)
async def generate_broadcast(
    request: GenerateBroadcastRequest,
    session: Session = Depends(get_session)
):
    ai_service = AIService()

    # Generate script with AI
    script_data = await ai_service.generate_broadcast(request)

    # Create broadcast record
    broadcast = Broadcast(
        title=script_data.get("title", "Untitled Broadcast"),
        station=request.station_id,
        frequency=script_data.get("frequency", "00.0 FM"),
        script=script_data.get("segments", []),
        duration=sum(seg.get("duration_estimate", 0) for seg in script_data.get("segments", [])),
        genre=request.genre,
        story_state=script_data.get("story_state", {})
    )

    session.add(broadcast)
    session.commit()
    session.refresh(broadcast)

    return BroadcastResponse(
        id=broadcast.id,
        title=broadcast.title,
        station=broadcast.station,
        frequency=broadcast.frequency,
        script=broadcast.script,
        duration=broadcast.duration,
        genre=broadcast.genre,
        story_state=broadcast.story_state
    )

@router.get("/", response_model=List[BroadcastResponse])
async def get_broadcasts(session: Session = Depends(get_session)):
    broadcasts = session.exec(select(Broadcast)).all()
    return [
        BroadcastResponse(
            id=b.id,
            title=b.title,
            station=b.station,
            frequency=b.frequency,
            script=b.script,
            duration=b.duration,
            genre=b.genre,
            story_state=b.story_state
        ) for b in broadcasts
    ]

@router.delete("/{broadcast_id}")
async def delete_broadcast(broadcast_id: int, session: Session = Depends(get_session)):
    broadcast = session.get(Broadcast, broadcast_id)
    if not broadcast:
        raise HTTPException(status_code=404, detail="Broadcast not found")
    session.delete(broadcast)
    session.commit()
    return {"message": "Broadcast deleted"}