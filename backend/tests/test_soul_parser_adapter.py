from pathlib import Path

import pytest

from app.utils.soul_parser import load_agent_soul


def write_character(root: Path) -> None:
    character_dir = root / "characters" / "lin_zhixia"
    character_dir.mkdir(parents=True)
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
- 禁止：过于频繁的send_message
""",
        encoding="utf-8",
    )


def test_legacy_soul_adapter_loads_from_explicit_content_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_character(tmp_path)
    other_cwd = tmp_path / "elsewhere"
    other_cwd.mkdir()
    monkeypatch.chdir(other_cwd)

    soul = load_agent_soul("lin_zhixia", content_root=tmp_path)

    assert soul["name"] == "林知夏"
    assert "自由插画师" in soul["identity"]
    assert "被真正理解" in soul["core_drive"]
    assert "成为别人的负担" in soul["core_fear"]
    assert "绝对不会说" in soul["behavior"]
    assert "回复简短自然" in soul["chat_style"]
    assert "## 核心驱动" in soul["raw_content"]
    assert "AI助手" not in soul["identity"]


def test_legacy_soul_adapter_raises_instead_of_defaulting_to_ai_assistant(
    tmp_path: Path,
) -> None:
    with pytest.raises(FileNotFoundError, match="soul.md"):
        load_agent_soul("lin_zhixia", content_root=tmp_path)
