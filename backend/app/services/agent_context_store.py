"""Application-level in-memory character context store."""

from engine.state.character_state import CharacterState
from engine.suspense.queue import SuspenseQueue


class AgentContextStore:
    def __init__(self) -> None:
        self._states: dict[str, CharacterState] = {}
        self._suspense_queues: dict[str, SuspenseQueue] = {}

    def state_for_agent(self, agent_id: str) -> CharacterState:
        if agent_id not in self._states:
            self._states[agent_id] = CharacterState()
        return self._states[agent_id]

    def suspense_for_agent(self, agent_id: str) -> SuspenseQueue:
        if agent_id not in self._suspense_queues:
            self._suspense_queues[agent_id] = SuspenseQueue(owner_id=agent_id)
        return self._suspense_queues[agent_id]


agent_context_store = AgentContextStore()
