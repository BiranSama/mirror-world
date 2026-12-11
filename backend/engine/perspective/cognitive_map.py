"""Single-character cognitive map."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass(frozen=True)
class Belief:
    about_id: str
    fact: str
    source: str
    confidence: float
    learned_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class CognitiveMap:
    def __init__(self, owner_id: str) -> None:
        self.owner_id = owner_id
        self._beliefs: dict[str, list[Belief]] = {}

    def add_belief(
        self,
        about_id: str,
        fact: str,
        source: str,
        confidence: float,
    ) -> Belief:
        belief = Belief(
            about_id=about_id,
            fact=fact,
            source=source,
            confidence=confidence,
        )
        self._beliefs.setdefault(about_id, []).append(belief)
        return belief

    def get_beliefs(self, about_id: str) -> list[Belief]:
        return list(self._beliefs.get(about_id, []))
