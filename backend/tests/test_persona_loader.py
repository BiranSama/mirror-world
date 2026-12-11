from pathlib import Path

import pytest

from engine.persona.loader import load_character


def write_character(root: Path) -> None:
    character_dir = root / "characters" / "lin_zhixia"
    skills_dir = character_dir / "skills"
    relationships_dir = character_dir / "relationships"
    skills_dir.mkdir(parents=True)
    relationships_dir.mkdir()

    (character_dir / "soul.md").write_text(
        """# 林知夏 · Soul

## 身份
26岁，上海，自由插画师。独居，养了一只猫叫"面条"。

## 核心驱动（Immutable）
渴望被真正理解。不是被夸，是被看见。

## 核心恐惧（Immutable）
成为别人的负担。所以很少主动求助。

## 世界观（Mutable）
- 相信细节比大道理更真实

## 行为逻辑准则
- 绝对不会说"我理解你的感受"这种话

## 对话风格
- 回复简短自然

## 工具偏好
- 倾向使用：share_content / react_with_silence / set_pending
- 禁止：过于频繁的send_message
""",
        encoding="utf-8",
    )
    (skills_dir / "chat.md").write_text("# Chat\n\n慢一点，像真人。", encoding="utf-8")
    (relationships_dir / "user_test.md").write_text(
        "# User\n\n普通朋友。", encoding="utf-8"
    )


def test_load_character_preserves_full_soul_and_content_files(tmp_path: Path) -> None:
    write_character(tmp_path)

    character = load_character("lin_zhixia", tmp_path)

    assert character.soul.name == "林知夏"
    assert "自由插画师" in character.soul.identity
    assert "被真正理解" in character.soul.core_drive
    assert "成为别人的负担" in character.soul.core_fear
    assert "细节比大道理更真实" in character.soul.worldview
    assert "绝对不会说" in character.soul.behavioral_logic
    assert "回复简短自然" in character.soul.chat_style
    assert "share_content" in character.soul.tool_preferences
    assert "过于频繁的send_message" in character.soul.forbiddens
    assert "## 核心驱动" in character.soul.raw
    assert character.skills["chat"] == "# Chat\n\n慢一点，像真人。"
    assert character.relationships["user_test"] == "# User\n\n普通朋友。"


def test_load_character_uses_explicit_root_not_process_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_character(tmp_path)
    other_cwd = tmp_path / "elsewhere"
    other_cwd.mkdir()
    monkeypatch.chdir(other_cwd)

    character = load_character("lin_zhixia", tmp_path)

    assert "自由插画师" in character.soul.identity


def test_load_character_raises_when_soul_is_missing(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="soul.md"):
        load_character("lin_zhixia", tmp_path)
