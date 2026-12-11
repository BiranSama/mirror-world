import json

import httpx
import pytest

from app.config import Settings
from app.services.llm_provider import (
    FakeProvider,
    KimiProvider,
    LLMService,
    MiniMaxProvider,
    OpenAICompatibleProvider,
    build_provider,
)


@pytest.mark.asyncio
async def test_fake_provider_returns_deterministic_response_and_records_call() -> None:
    provider = FakeProvider(response="local reply")
    messages = [{"role": "user", "content": "hello"}]

    response = await provider.complete(messages, max_tokens=123, temperature=0.4)

    assert response == "local reply"
    assert provider.calls == [
        {
            "messages": messages,
            "max_tokens": 123,
            "temperature": 0.4,
        }
    ]


@pytest.mark.asyncio
async def test_llm_service_uses_injected_provider() -> None:
    provider = FakeProvider(response="service reply")
    service = LLMService(provider=provider)

    response = await service.generate_response(
        [{"role": "user", "content": "ping"}],
        max_tokens=64,
        temperature=0.2,
    )

    assert response == "service reply"
    assert provider.calls[0]["max_tokens"] == 64
    assert provider.calls[0]["temperature"] == 0.2


def test_build_provider_returns_fake_for_fake_and_local_names() -> None:
    assert isinstance(build_provider("fake"), FakeProvider)
    assert isinstance(build_provider("local"), FakeProvider)


def test_build_provider_keeps_optional_real_providers_constructible() -> None:
    kimi = build_provider("kimi", kimi_api_key="dummy-kimi-key")
    minimax = build_provider(
        "minimax",
        minimax_api_key="dummy-minimax-key",
        minimax_group_id="dummy-group",
    )

    assert isinstance(kimi, KimiProvider)
    assert isinstance(minimax, MiniMaxProvider)


def test_build_provider_returns_openai_compatible_with_custom_config() -> None:
    provider = build_provider(
        "openai_compatible",
        llm_api_key="dummy-api-key",
        llm_base_url="https://example.test/v1/",
        llm_model="custom-model",
    )

    assert isinstance(provider, OpenAICompatibleProvider)
    assert provider.api_key == "dummy-api-key"
    assert provider.base_url == "https://example.test/v1"
    assert provider.model == "custom-model"


@pytest.mark.asyncio
async def test_openai_compatible_provider_posts_chat_completion_request() -> None:
    requests: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "custom reply"}}]},
        )

    provider = OpenAICompatibleProvider(
        api_key="secret-key",
        base_url="https://provider.example/v1/",
        model="custom-model",
        transport=httpx.MockTransport(handler),
    )

    response = await provider.complete(
        [{"role": "user", "content": "hello"}],
        max_tokens=123,
        temperature=0.4,
    )

    assert response == "custom reply"
    assert len(requests) == 1
    request = requests[0]
    assert str(request.url) == "https://provider.example/v1/chat/completions"
    assert request.headers["Authorization"] == "Bearer secret-key"
    payload = json.loads(request.content)
    assert payload == {
        "model": "custom-model",
        "messages": [{"role": "user", "content": "hello"}],
        "max_tokens": 123,
        "temperature": 0.4,
    }


def test_build_provider_rejects_unknown_provider() -> None:
    with pytest.raises(ValueError, match="Unsupported provider"):
        build_provider("unknown")


def test_settings_accepts_fake_and_local_provider_names() -> None:
    assert Settings(default_llm_provider="fake").default_llm_provider == "fake"
    assert Settings(default_llm_provider="local").default_llm_provider == "local"
    assert (
        Settings(default_llm_provider="openai_compatible").default_llm_provider
        == "openai_compatible"
    )
