# MAYA Runbook

## Start Order

1. Start backend API
2. Start interaction layer
3. Start frontend dashboard
4. Start decoy website target (optional)
5. Run attack simulator profile

## Stop Order

1. Stop simulator
2. Stop decoy website
3. Stop interaction layer
4. Stop frontend
5. Stop backend

## Demo Sequence

1. Open dashboard and observe no active sessions.
2. Start decoy website: `python /home/admin/maya/decoy_site/server.py`.
3. Send test probes:
   - `curl "http://127.0.0.1:8090/search?q=' OR 1=1--"`
   - `curl "http://127.0.0.1:8090/export?file=../../etc/passwd"`
4. Confirm live `webapp` session creation and event stream in dashboard.
5. Run `python simulator.py --profile intrusion` for multi-stage SSH progression.
6. Use replay button for historical timeline playback.

## Data Artifacts

- Persistent DB: `logs/maya.db`
- Session events: table `events`
- Session metadata: table `sessions`
