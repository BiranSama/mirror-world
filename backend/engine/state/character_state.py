"""Minimal single-character state model."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class CharacterState:
    mood: str = "neutral"
    energy: float = 0.5
    availability: str = "available"
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def update(
        self,
        mood: str | None = None,
        energy: float | None = None,
        availability: str | None = None,
        updated_at: datetime | None = None,
    ) -> "CharacterState":
        if mood is not None:
            self.mood = mood
        if energy is not None:
            self.energy = energy
        if availability is not None:
            self.availability = availability
        self.updated_at = updated_at or datetime.now(timezone.utc)
        return self

    def to_prompt_lines(self) -> list[str]:
        return [
            f"mood: {self.mood}",
            f"energy: {self.energy}",
            f"availability: {self.availability}",
            f"updated_at: {self.updated_at.isoformat()}",
        ]

