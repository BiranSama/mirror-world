import importlib.util
from pathlib import Path


def load_cli_module():
    script_path = Path(__file__).resolve().parents[2] / "scripts" / "cli_chat_v2.py"
    spec = importlib.util.spec_from_file_location("cli_chat_v2", script_path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_chunk_display_content_accepts_schema_dicts() -> None:
    cli = load_cli_module()

    assert cli.chunk_display_content({"content": "你好", "chunk_index": 0}) == "你好"
    assert cli.chunk_display_content("旧格式") == "旧格式"
