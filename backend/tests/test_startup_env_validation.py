from pathlib import Path

import pytest

from scripts.validate_startup_env import StartupConfigError, validate_startup_env


def write_env(tmp_path: Path, content: str) -> Path:
    env_file = tmp_path / ".env"
    env_file.write_text(content, encoding="utf-8")
    return env_file


def test_validate_startup_env_accepts_kimi_when_key_is_set(tmp_path: Path) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=kimi",
                "KIMI_API_KEY=sk-real-key",
            ]
        ),
    )

    result = validate_startup_env(env_file)

    assert result.provider == "kimi"
    assert result.required_keys == ("KIMI_API_KEY",)


def test_validate_startup_env_rejects_blank_kimi_key(tmp_path: Path) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=kimi",
                "KIMI_API_KEY=",
            ]
        ),
    )

    with pytest.raises(StartupConfigError, match="KIMI_API_KEY"):
        validate_startup_env(env_file)


def test_validate_startup_env_rejects_example_placeholders(tmp_path: Path) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=minimax",
                "MINIMAX_API_KEY=your_minimax_key_here",
                "MINIMAX_GROUP_ID=your_group_id_here",
            ]
        ),
    )

    with pytest.raises(StartupConfigError, match="MINIMAX_API_KEY"):
        validate_startup_env(env_file)


def test_validate_startup_env_accepts_local_without_api_keys(tmp_path: Path) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=local",
                "KIMI_API_KEY=",
                "MINIMAX_API_KEY=",
            ]
        ),
    )

    result = validate_startup_env(env_file)

    assert result.provider == "local"
    assert result.required_keys == ()


def test_validate_startup_env_accepts_openai_compatible_custom_config(
    tmp_path: Path,
) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=openai_compatible",
                "LLM_BASE_URL=https://provider.example/v1",
                "LLM_API_KEY=sk-real-key",
                "LLM_MODEL=custom-model",
            ]
        ),
    )

    result = validate_startup_env(env_file)

    assert result.provider == "openai_compatible"
    assert result.required_keys == ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL")


def test_validate_startup_env_rejects_openai_compatible_missing_model(
    tmp_path: Path,
) -> None:
    env_file = write_env(
        tmp_path,
        "\n".join(
            [
                "DEFAULT_LLM_PROVIDER=openai_compatible",
                "LLM_BASE_URL=https://provider.example/v1",
                "LLM_API_KEY=sk-real-key",
            ]
        ),
    )

    with pytest.raises(StartupConfigError, match="LLM_MODEL"):
        validate_startup_env(env_file)
