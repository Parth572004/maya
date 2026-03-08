from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session as ORMSession

from backend.app.database import Base, engine as db_engine, get_db
from backend.app.schemas import EventOut, InteractionIn, InteractionOut, SessionOut
from backend.app.services.events import EventBroadcaster
from backend.app.services.repository import MayaRepository
from deception_engine.engine import DeceptionEngine

app = FastAPI(title="MAYA Backend", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

deception_engine = DeceptionEngine()
broadcaster = EventBroadcaster()


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=db_engine)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "maya-backend"}


@app.post("/api/v1/interactions", response_model=InteractionOut)
def ingest_interaction(payload: InteractionIn, db: ORMSession = Depends(get_db)) -> InteractionOut:
    repo = MayaRepository(db)
    session = repo.get_or_create_session(payload.source, payload.service, payload.session_hint)

    analysis = deception_engine.analyze(command=payload.command, current_stage=session.stage)

    event = repo.append_event(
        session=session,
        service=payload.service,
        command=payload.command,
        behavior=analysis.behavior,
        decision=analysis.decision,
        response=analysis.response,
        stage=analysis.stage,
    )
    db.commit()

    broadcaster.publish(
        {
            "type": "interaction",
            "event_id": event.id,
            "session_id": session.id,
            "service": payload.service,
            "source": payload.source,
            "command": payload.command,
            "behavior": analysis.behavior,
            "decision": analysis.decision,
            "response": analysis.response,
            "stage": analysis.stage,
            "timestamp": event.timestamp.isoformat(),
        }
    )

    return InteractionOut(
        session_id=session.id,
        behavior=analysis.behavior,
        stage=analysis.stage,
        decision=analysis.decision,
        response=analysis.response,
    )


@app.get("/api/v1/sessions", response_model=list[SessionOut])
def list_sessions(db: ORMSession = Depends(get_db)) -> list[SessionOut]:
    repo = MayaRepository(db)
    return [SessionOut.model_validate(item) for item in repo.list_sessions()]


@app.get("/api/v1/sessions/{session_id}", response_model=SessionOut)
def get_session(session_id: str, db: ORMSession = Depends(get_db)) -> SessionOut:
    repo = MayaRepository(db)
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return SessionOut.model_validate(session)


@app.get("/api/v1/sessions/{session_id}/events", response_model=list[EventOut])
def get_session_events(session_id: str, db: ORMSession = Depends(get_db)) -> list[EventOut]:
    repo = MayaRepository(db)
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return [EventOut.model_validate(item) for item in repo.get_events(session_id)]


@app.get("/api/v1/replay/{session_id}")
def replay(session_id: str, db: ORMSession = Depends(get_db)) -> dict:
    repo = MayaRepository(db)
    session = repo.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    events = repo.get_events(session_id)
    return {
        "session": SessionOut.model_validate(session),
        "events": [EventOut.model_validate(item) for item in events],
    }


@app.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await websocket.accept()
    try:
        async for message in broadcaster.subscribe():
            await websocket.send_text(message)
    except WebSocketDisconnect:
        return
