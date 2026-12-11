"""Application-level in-memory memory streams."""

from engine.memory.stream import MemoryStream


class MemoryStore:
    def __init__(self) -> None:
        self._streams: dict[str, MemoryStream] = {}

    def for_agent(self, agent_id: str) -> MemoryStream:
        if agent_id not in self._streams:
            self._streams[agent_id] = MemoryStream(owner_id=agent_id)
        return self._streams[agent_id]


memory_store = MemoryStore()
