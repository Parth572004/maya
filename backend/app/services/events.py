import asyncio
import json
from collections.abc import AsyncIterator


class EventBroadcaster:
    """In-memory pub/sub for real-time dashboard updates."""

    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str]] = set()

    def publish(self, payload: dict) -> None:
        message = json.dumps(payload, default=str)
        for queue in list(self._subscribers):
            queue.put_nowait(message)

    async def subscribe(self) -> AsyncIterator[str]:
        queue: asyncio.Queue[str] = asyncio.Queue()
        self._subscribers.add(queue)
        try:
            while True:
                yield await queue.get()
        finally:
            self._subscribers.discard(queue)
