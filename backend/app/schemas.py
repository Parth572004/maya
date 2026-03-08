from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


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
    risk_score: int
    confidence: float
    recommended_action: str


class SessionOut(BaseModel):
    id: str
    source: str
    service: str
    stage: int
    created_at: datetime
    last_seen: datetime
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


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

    model_config = ConfigDict(from_attributes=True)


class SessionSummaryOut(BaseModel):
    session: SessionOut
    total_events: int
    behaviors: dict[str, int]
    latest_command: Optional[str] = None
    high_risk_events: int


class MetricsOverviewOut(BaseModel):
    total_sessions: int
    active_sessions: int
    total_events: int
    high_risk_sessions: int
    stage_distribution: dict[int, int]
    behavior_distribution: dict[str, int]
    top_commands: list[str]
