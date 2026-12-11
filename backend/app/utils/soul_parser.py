"""Compatibility adapter for loading character soul data."""

from pathlib import Path
from typing import Any

from engine.persona.loader import load_character


DEFAULT_CONTENT_ROOT = Path(__file__).resolve().parents[2] / "content"


def load_agent_soul(agent_id: str, content_root: Path | str | None = None) -> dict[str, Any]:
    """Load full character soul data for legacy app services.

    Missing character files are treated as configuration errors. Falling back
    to a generic assistant personality would violate the product contract.
    """

    character = load_character(agent_id, content_root or DEFAULT_CONTENT_ROOT)
    soul = character.soul

    return {
        "name": soul.name or agent_id,
        "identity": soul.identity,
        "core_drive": soul.core_drive,
        "core_fear": soul.core_fear,
        "worldview": soul.worldview,
        "behavior": soul.behavioral_logic,
        "chat_style": soul.chat_style,
        "tool_preferences": soul.tool_preferences,
        "forbiddens": soul.forbiddens,
        "skills": character.skills,
        "relationships": character.relationships,
        "raw_content": soul.raw,
    }
