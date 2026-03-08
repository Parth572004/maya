import asyncio

from backend.app.database import Base, engine as db_engine, SessionLocal
from backend.app.main import (
    get_session_events,
    ingest_interaction,
    list_sessions,
    metrics_overview,
    session_summary,
)
from backend.app.schemas import InteractionIn


def run(coro):
    return asyncio.run(coro)


def reset_db() -> None:
    Base.metadata.drop_all(bind=db_engine)
    Base.metadata.create_all(bind=db_engine)


def test_interaction_creates_session_and_event() -> None:
    reset_db()
    db = SessionLocal()
    try:
        payload = InteractionIn(service='ssh', source='127.0.0.1:50001', command='whoami', session_hint=None)
        result = run(ingest_interaction(payload, db))

        assert result.behavior == 'reconnaissance'
        assert result.stage == 1
        assert result.risk_score >= 30

        sessions = run(list_sessions(service=None, min_stage=None, active_only=False, db=db))
        assert len(sessions) == 1
        assert sessions[0].id == result.session_id

        events = run(get_session_events(result.session_id, behavior=None, db=db))
        assert len(events) == 1
        assert events[0].command == 'whoami'
    finally:
        db.close()


def test_summary_and_metrics_endpoints() -> None:
    reset_db()
    db = SessionLocal()
    try:
        source = '127.0.0.1:50002'
        run(ingest_interaction(InteractionIn(service='ssh', source=source, command='whoami'), db))
        second = run(ingest_interaction(InteractionIn(service='ssh', source=source, command='ssh admin@10.0.1.8'), db))

        summary = run(session_summary(second.session_id, db))
        assert summary.total_events == 2
        assert summary.high_risk_events == 1
        assert summary.latest_command == 'ssh admin@10.0.1.8'

        overview = run(metrics_overview(db))
        assert overview.total_sessions >= 1
        assert overview.total_events >= 2
        assert 'reconnaissance' in overview.behavior_distribution
    finally:
        db.close()
