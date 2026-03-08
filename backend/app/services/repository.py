from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import func, select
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
        session.last_seen = datetime.now(UTC)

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

    def list_sessions(
        self,
        service: str | None = None,
        min_stage: int | None = None,
        active_only: bool = False,
    ) -> list[Session]:
        query = select(Session)
        if service:
            query = query.where(Session.service == service)
        if min_stage is not None:
            query = query.where(Session.stage >= min_stage)
        if active_only:
            query = query.where(Session.is_active.is_(True))
        query = query.order_by(Session.last_seen.desc())
        return list(self.db.execute(query).scalars().all())

    def get_session(self, session_id: str) -> Session | None:
        return self.db.get(Session, session_id)

    def get_events(self, session_id: str, behavior: str | None = None) -> list[Event]:
        query = select(Event).where(Event.session_id == session_id)
        if behavior:
            query = query.where(Event.behavior == behavior)
        query = query.order_by(Event.timestamp.asc())
        return list(self.db.execute(query).scalars().all())

    def behavior_distribution(self, session_id: str | None = None) -> dict[str, int]:
        query = select(Event.behavior, func.count(Event.id))
        if session_id:
            query = query.where(Event.session_id == session_id)
        query = query.group_by(Event.behavior)
        rows = self.db.execute(query).all()
        return {behavior: count for behavior, count in rows}

    def stage_distribution(self) -> dict[int, int]:
        rows = self.db.execute(
            select(Session.stage, func.count(Session.id)).group_by(Session.stage)
        ).all()
        return {stage: count for stage, count in rows}

    def total_events(self) -> int:
        return int(self.db.execute(select(func.count(Event.id))).scalar_one())

    def total_sessions(self) -> int:
        return int(self.db.execute(select(func.count(Session.id))).scalar_one())

    def active_sessions(self) -> int:
        return int(
            self.db.execute(
                select(func.count(Session.id)).where(Session.is_active.is_(True))
            ).scalar_one()
        )

    def high_risk_sessions(self) -> int:
        return int(
            self.db.execute(
                select(func.count(Session.id)).where(Session.stage >= 3)
            ).scalar_one()
        )

    def top_commands(self, limit: int = 5) -> list[str]:
        rows = self.db.execute(
            select(Event.command, func.count(Event.id))
            .group_by(Event.command)
            .order_by(func.count(Event.id).desc(), Event.command.asc())
            .limit(limit)
        ).all()
        return [command for command, _ in rows]
