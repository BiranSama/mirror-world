#!/usr/bin/env python3
"""Validate startup environment before launching the backend."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path


DEFAULT_PROVIDER = "kimi"
PROVIDER_REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "kimi": ("KIMI_API_KEY",),
    "minimax": ("MINIMAX_API_KEY", "MINIMAX_GROUP_ID"),
    "anthropic": ("ANTHROPIC_API_KEY",),
    "fake": (),
    "local": (),
    "openai_compatible": ("LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL"),
}


class StartupConfigError(RuntimeError):
    """Raised when the startup environment is not ready."""


@dataclass(frozen=True)
class StartupConfigResult:
    provider: str
    required_keys: tuple[str, ...]


def read_env_file(env_file: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in env_file.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, raw_value = line.split("=", 1)
        key = key.strip()
        if not key:
            continue

        value = raw_value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def is_configured(value: str) -> bool:
    normalized = value.strip()
    if not normalized:
        return False
    return not normalized.lower().startswith("your_")


def resolve_provider(raw_provider: str | None) -> str:
    provider = (raw_provider or DEFAULT_PROVIDER).strip().lower()
    return provider or DEFAULT_PROVIDER


def validate_startup_env(env_file: Path) -> StartupConfigResult:
    if not env_file.is_file():
        raise StartupConfigError(f"Missing environment file: {env_file}")

    values = read_env_file(env_file)
    provider = resolve_provider(values.get("DEFAULT_LLM_PROVIDER"))

    if provider not in PROVIDER_REQUIRED_KEYS:
        expected = ", ".join(sorted(PROVIDER_REQUIRED_KEYS))
        raise StartupConfigError(
            f"Unsupported DEFAULT_LLM_PROVIDER={provider!r}. Expected one of: {expected}."
        )

    required_keys = PROVIDER_REQUIRED_KEYS[provider]
    missing_keys = [
        key for key in required_keys if not is_configured(values.get(key, ""))
    ]
    if missing_keys:
        missing = ", ".join(missing_keys)
        raise StartupConfigError(
            f"DEFAULT_LLM_PROVIDER={provider!r} requires configured value(s) for: {missing}"
        )

    return StartupConfigResult(provider=provider, required_keys=required_keys)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate startup environment configuration."
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        required=True,
        help="Path to the environment file that startup scripts should validate.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = validate_startup_env(args.env_file)
    except StartupConfigError as exc:
        print(f"ERROR: {exc}")
        return 1

    required = ", ".join(result.required_keys) if result.required_keys else "none"
    print(f"OK: startup config ready (provider={result.provider}, required={required})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
