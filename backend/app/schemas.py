from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class InteractionIn(BaseModel):
    service: str = Field(default="ssh")
    source: str
    command: str
    session_hint: Optional[str] = None


class InteractionOut(BaseModel):
    session_id: str
    behavior: str
    stage: int
    decision: str
    response: str


class SessionOut(BaseModel):
    id: str
    source: str
    service: str
    stage: int
    created_at: datetime
    last_seen: datetime
    is_active: bool

    class Config:
        from_attributes = True


class EventOut(BaseModel):
    id: int
    session_id: str
    timestamp: datetime
    service: str
    command: str
    behavior: str
    decision: str
    response: str
    stage: int

    class Config:
        from_attributes = True
