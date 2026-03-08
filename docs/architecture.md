# MAYA Architecture

## 1. Purpose

MAYA is a deception-first DMZ simulation platform that traps attacker workflows in synthetic infrastructure.
The system prioritizes observability and controlled attacker progression instead of direct blocking.

## 2. High-Level Components

1. Interaction Layer (Go)
- Exposes fake SSH, fake HTTP, and fake database services.
- Accepts attacker input and forwards command text to backend API.
- Never executes system commands.

2. Deception Engine (Python module)
- Classifies behavior (recon, exploitation, lateral movement, etc.).
- Determines deception stage progression.
- Generates believable synthetic command output.

3. Backend Orchestrator (FastAPI)
- Maintains sessions and events in SQLite.
- Calls deception engine.
- Publishes live events via WebSocket.
- Provides replay and intelligence APIs.

4. Attack Simulator (Python)
- Simulates attacker profiles and command sequences.
- Connects to fake SSH service to drive demonstrations.

5. Operator Dashboard (React + TypeScript)
- Displays live sessions and command/event timelines.
- Shows deception stage and behavior classification.
- Supports replay of historical session events.

## 3. Trust Boundaries and Safety

- DMZ boundary: interaction layer is isolated and only talks to backend HTTP API.
- No shell execution: commands are handled as plain text only.
- Data plane is local: SQLite in `logs/maya.db` and local export files.
- Outbound calls are not required for attack handling.

## 4. Data Flow

1. Attacker connects to fake SSH service.
2. Command text is captured and posted to `/api/v1/interactions`.
3. Backend resolves/creates session and calls deception engine.
4. Deception response + metadata is stored as event.
5. Event is broadcast to dashboard through `/ws/events`.
6. Dashboard updates live; replay can later fetch all session events.

## 5. Deception Stages

- Stage 0: Initial foothold illusion.
- Stage 1: Recon funneling.
- Stage 2: Privilege/escalation illusion.
- Stage 3: Lateral movement illusion.
- Stage 4: Exfiltration decoy endpoint.

Progression is based on behavior classification and command count.

## 6. Persistence Model

### Table: sessions
- `id` (UUID string)
- `source` (attacker identifier)
- `service` (e.g. ssh)
- `stage` (integer 0-4)
- `created_at`
- `last_seen`
- `is_active`

### Table: events
- `id` (autoincrement)
- `session_id` (FK -> sessions.id)
- `timestamp`
- `service`
- `command`
- `behavior`
- `decision`
- `response`
- `stage`

## 7. Extensibility

- Add fake HTTP/DB services in interaction layer and map to same backend interaction API.
- Replace static deception rules with pluggable strategy classes.
- Add export formats and richer replay analytics.
