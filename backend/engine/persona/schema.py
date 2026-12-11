"""Persona data contracts."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Soul:
    name: str
    identity: str
    core_drive: str
    core_fear: str
    worldview: str
    behavioral_logic: str
    chat_style: str
    tool_preferences: str
    forbiddens: list[str] = field(default_factory=list)
    raw: str = ""


@dataclass(frozen=True)
class Character:
    character_id: str
    soul: Soul
    skills: dict[str, str]
    relationships: dict[str, str]
