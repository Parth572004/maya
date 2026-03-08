# MAYA (Modular Adversary Yielding Architecture)

MAYA is a local-only cybersecurity deception prototype for legal research and demonstration.
It simulates attacker progression inside a controlled DMZ environment where all responses are fake,
commands are never executed, and operator visibility is real-time.

## Safety Guarantees

- No interaction with real infrastructure.
- No attacker command is executed on the host.
- Interaction layer only forwards text commands to a deception API.
- Deception engine returns synthetic responses.
- All data remains local (SQLite + local logs).

## Monorepo Layout

```
maya/
├── backend/             # FastAPI orchestration, APIs, WebSocket, SQLite persistence
├── deception_engine/    # Behavioral classification and fake-response logic
├── interaction_layer/   # Go-based fake SSH service in DMZ style
├── attack_simulator/    # Scripted attacker behavior for demonstrations
├── decoy_site/          # Fake web target wired to backend telemetry
├── frontend/            # React + TypeScript operator dashboard
├── logs/                # SQLite database and exported replay logs
├── docs/                # Architecture and API docs
└── diagrams/            # Mermaid architecture diagrams
```

## Quick Start

Prerequisites:

- Python 3.11+
- Go 1.22+
- Node.js 20+

From repo root (`/home/admin/maya`):

1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e .
cd ..
PYTHONPATH=/home/admin/maya backend/.venv/bin/uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

2. Interaction layer (fake SSH/HTTP/DB)

```bash
cd interaction_layer
go run .
```

Default listeners:
- fake SSH: `:2222`
- fake HTTP: `:8088`
- fake DB: `:33060`

3. Frontend dashboard

```bash
cd frontend
npm install
npm run dev
```

4. Attack simulator

```bash
cd attack_simulator
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python simulator.py --host 127.0.0.1 --port 2222 --profile recon
```

5. Decoy website target (optional)

```bash
python decoy_site/server.py
```

Default listener:
- fake web app: `:8090`

Dashboard default URL: `http://localhost:5173`

## API and Design Docs

- `docs/architecture.md`
- `docs/api.md`
- `diagrams/system_architecture.mmd`
