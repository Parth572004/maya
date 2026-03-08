from __future__ import annotations

from datetime import datetime
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session as ORMSession

from backend.app.models import Event, Session


class MayaRepository:
    def __init__(self, db: ORMSession):
        self.db = db

    def get_or_create_session(self, source: str, service: str, session_hint: str | None = None) -> Session:
        if session_hint:
            existing = self.db.get(Session, session_hint)
            if existing:
                return existing

        query = (
            select(Session)
            .where(Session.source == source)
            .where(Session.service == service)
            .where(Session.is_active.is_(True))
            .order_by(Session.last_seen.desc())
        )
        session = self.db.execute(query).scalars().first()
        if session:
            return session

        session = Session(id=str(uuid4()), source=source, service=service, stage=0)
        self.db.add(session)
        self.db.flush()
        return session

    def append_event(
        self,
        session: Session,
        service: str,
        command: str,
        behavior: str,
        decision: str,
        response: str,
        stage: int,
    ) -> Event:
        session.stage = stage
        session.last_seen = datetime.utcnow()

        event = Event(
            session_id=session.id,
            service=service,
            command=command,
            behavior=behavior,
            decision=decision,
            response=response,
            stage=stage,
        )
        self.db.add(event)
        self.db.flush()
        return event

    def list_sessions(self) -> list[Session]:
        query = select(Session).order_by(Session.last_seen.desc())
        return list(self.db.execute(query).scalars().all())

    def get_session(self, session_id: str) -> Session | None:
        return self.db.get(Session, session_id)

    def get_events(self, session_id: str) -> list[Event]:
        query = select(Event).where(Event.session_id == session_id).order_by(Event.timestamp.asc())
        return list(self.db.execute(query).scalars().all())
