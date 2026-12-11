"""Load character content from Markdown files."""

from pathlib import Path

from engine.persona.schema import Character, Soul


SECTION_ALIASES = {
    "identity": ("身份", "Identity"),
    "core_drive": ("核心驱动", "Core Drive"),
    "core_fear": ("核心恐惧", "Core Fear"),
    "worldview": ("世界观", "Worldview"),
    "behavioral_logic": ("行为逻辑准则", "行为逻辑", "Behavioral Logic"),
    "chat_style": ("对话风格", "聊天风格", "Chat Style"),
    "tool_preferences": ("工具偏好", "Tool Preferences"),
}


def load_character(character_id: str, root: Path | str) -> Character:
    """Load a character from an explicit content root.

    The root may point either to a content directory containing
    ``characters/<id>/`` or directly to a directory containing ``<id>/``.
    """

    content_root = Path(root).expanduser().resolve()
    character_dir = _resolve_character_dir(content_root, character_id)
    soul = _load_soul(character_dir / "soul.md")

    return Character(
        character_id=character_id,
        soul=soul,
        skills=_load_markdown_dir(character_dir / "skills"),
        relationships=_load_markdown_dir(character_dir / "relationships"),
    )


def _resolve_character_dir(root: Path, character_id: str) -> Path:
    candidates = (root / "characters" / character_id, root / character_id)
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def _load_soul(path: Path) -> Soul:
    if not path.exists():
        raise FileNotFoundError(f"Character soul.md not found: {path}")

    raw = path.read_text(encoding="utf-8")
    sections = _parse_sections(raw)

    return Soul(
        name=_parse_name(raw),
        identity=_section(sections, "identity"),
        core_drive=_section(sections, "core_drive"),
        core_fear=_section(sections, "core_fear"),
        worldview=_section(sections, "worldview"),
        behavioral_logic=_section(sections, "behavioral_logic"),
        chat_style=_section(sections, "chat_style"),
        tool_preferences=_section(sections, "tool_preferences"),
        forbiddens=_extract_forbiddens(_section(sections, "tool_preferences")),
        raw=raw,
    )


def _parse_name(raw: str) -> str:
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.startswith("# "):
            return stripped[2:].split("·", 1)[0].strip()
    return ""


def _parse_sections(raw: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current_title: str | None = None

    for line in raw.splitlines():
        if line.startswith("## "):
            current_title = line[3:].strip()
            sections[current_title] = []
        elif current_title is not None:
            sections[current_title].append(line)

    return {title: "\n".join(lines).strip() for title, lines in sections.items()}


def _section(sections: dict[str, str], field_name: str) -> str:
    aliases = SECTION_ALIASES[field_name]
    for title, content in sections.items():
        if any(title.startswith(alias) for alias in aliases):
            return content
    return ""


def _extract_forbiddens(tool_preferences: str) -> list[str]:
    forbiddens: list[str] = []
    for line in tool_preferences.splitlines():
        stripped = line.strip()
        if "禁止" in stripped:
            forbidden = stripped.lstrip("-").strip()
            if "：" in forbidden:
                forbidden = forbidden.split("：", 1)[1].strip()
            elif ":" in forbidden:
                forbidden = forbidden.split(":", 1)[1].strip()
            forbiddens.append(forbidden)
    return forbiddens


def _load_markdown_dir(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}

    return {
        item.stem: item.read_text(encoding="utf-8")
        for item in sorted(path.glob("*.md"))
        if item.is_file()
    }
