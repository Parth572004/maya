# MAYA Runbook

## Start Order

1. Start backend API
2. Start interaction layer
3. Start frontend dashboard
4. Run attack simulator profile

## Stop Order

1. Stop simulator
2. Stop interaction layer
3. Stop frontend
4. Stop backend

## Demo Sequence

1. Open dashboard and observe no active sessions.
2. Run `python simulator.py --profile recon`.
3. Confirm live session creation and event stream in dashboard.
4. Run `--profile intrusion` for multi-stage progression.
5. Use replay button for historical timeline playback.

## Data Artifacts

- Persistent DB: `logs/maya.db`
- Session events: table `events`
- Session metadata: table `sessions`
