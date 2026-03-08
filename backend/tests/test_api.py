import json
import unittest

try:
    from fastapi.testclient import TestClient
    from backend.app.database import Base, engine as db_engine
    from backend.app.main import app
    HAS_FASTAPI = True
except ModuleNotFoundError:
    HAS_FASTAPI = False


class TestMayaAPI(unittest.TestCase):
    def setUp(self) -> None:
        if not HAS_FASTAPI:
            self.skipTest("fastapi not installed in this environment")
        Base.metadata.drop_all(bind=db_engine)
        Base.metadata.create_all(bind=db_engine)
        self.client = TestClient(app)

    def test_interaction_creates_session_and_event(self) -> None:
        payload = {
            "service": "ssh",
            "source": "127.0.0.1:50001",
            "command": "whoami",
            "session_hint": None,
        }
        resp = self.client.post("/api/v1/interactions", json=payload)
        self.assertEqual(resp.status_code, 200)

        body = resp.json()
        self.assertEqual(body["behavior"], "reconnaissance")
        self.assertEqual(body["stage"], 1)
        session_id = body["session_id"]

        sessions = self.client.get("/api/v1/sessions")
        self.assertEqual(sessions.status_code, 200)
        self.assertEqual(len(sessions.json()), 1)
        self.assertEqual(sessions.json()[0]["id"], session_id)

        events = self.client.get(f"/api/v1/sessions/{session_id}/events")
        self.assertEqual(events.status_code, 200)
        self.assertEqual(len(events.json()), 1)
        self.assertEqual(events.json()[0]["command"], "whoami")

    def test_replay_endpoint_returns_session_timeline(self) -> None:
        source = "127.0.0.1:50002"
        self.client.post("/api/v1/interactions", json={"service": "ssh", "source": source, "command": "whoami"})
        second = self.client.post("/api/v1/interactions", json={"service": "ssh", "source": source, "command": "ssh admin@10.0.1.8"})
        session_id = second.json()["session_id"]

        replay = self.client.get(f"/api/v1/replay/{session_id}")
        self.assertEqual(replay.status_code, 200)

        data = replay.json()
        self.assertEqual(data["session"]["id"], session_id)
        self.assertEqual(len(data["events"]), 2)

    def test_websocket_stream_receives_interaction_events(self) -> None:
        with self.client.websocket_connect("/ws/events") as ws:
            post = self.client.post(
                "/api/v1/interactions",
                json={
                    "service": "ssh",
                    "source": "127.0.0.1:50003",
                    "command": "uname -a",
                },
            )
            self.assertEqual(post.status_code, 200)

            message = ws.receive_text()
            payload = json.loads(message)
            self.assertEqual(payload["type"], "interaction")
            self.assertEqual(payload["command"], "uname -a")
            self.assertEqual(payload["session_id"], post.json()["session_id"])


if __name__ == "__main__":
    unittest.main()
