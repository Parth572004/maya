# MAYA Backend API

Base URL: `http://localhost:8000`

## Health

- `GET /health`

## Interaction Ingestion

- `POST /api/v1/interactions`

Request:

```json
{
  "service": "ssh",
  "source": "192.168.1.40:51234",
  "command": "whoami",
  "session_hint": null
}
```

Response:

```json
{
  "session_id": "2bcf2a5f-b2af-4e78-a095-7f58f6578b25",
  "behavior": "reconnaissance",
  "stage": 1,
  "decision": "allow_progress",
  "response": "www-data"
}
```

## Session Intelligence

- `GET /api/v1/sessions`
- `GET /api/v1/sessions/{session_id}`
- `GET /api/v1/sessions/{session_id}/events`
- `GET /api/v1/replay/{session_id}`

## Real-Time Stream

- `GET /ws/events` (WebSocket)

Each pushed message is a JSON event containing session + interaction metadata.

