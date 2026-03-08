# MAYA Decoy Website

Local-only fake website target for safe attack simulation.

## Start

Run with system Python:

```bash
python /home/admin/maya/decoy_site/server.py
```

Optional env vars:

- `MAYA_DECOY_HOST` (default `127.0.0.1`)
- `MAYA_DECOY_PORT` (default `8090`)
- `MAYA_BACKEND_URL` (default `http://127.0.0.1:8000/api/v1/interactions`)

## Purpose

- Exposes fake login/search/admin/export routes.
- Forwards each request to MAYA backend as a `webapp` interaction.
- Persists backend session with cookie `MAYA-SID`.

## Example Attack Traffic

```bash
# SQL injection-style probe
curl "http://127.0.0.1:8090/search?q=' OR 1=1--"

# Path traversal-style probe
curl "http://127.0.0.1:8090/export?file=../../etc/passwd"

# Brute-force style login payload
curl -i -X POST "http://127.0.0.1:8090/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data "username=admin' OR 1=1--&password=test123"
```

Watch the MAYA dashboard for new `webapp` sessions/events.
