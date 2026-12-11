"""Unified LLM provider boundary."""

from typing import Dict, List, Protocol

import httpx

from app.config import settings


class LLMProvider(Protocol):
    """Provider contract used by LLMService."""

    async def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        """Return assistant text for chat-style prompt messages."""
        ...


class FakeProvider:
    """Deterministic local provider for tests and offline smoke paths."""

    def __init__(self, response: str = "fake local response"):
        self.response = response
        self.calls: list[dict] = []

    async def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        self.calls.append(
            {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        return self.response


class KimiProvider:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.moonshot.cn/v1"
        self.model = "moonshot-v1-8k"

    async def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return await self.complete(messages, max_tokens, temperature)


class MiniMaxProvider:
    def __init__(self, api_key: str, group_id: str):
        self.api_key = api_key
        self.group_id = group_id
        self.base_url = "https://api.minimax.chat/v1"

    async def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/text/chatcompletion_v2",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "abab6.5-chat",
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
                params={"GroupId": self.group_id},
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return await self.complete(messages, max_tokens, temperature)


class OpenAICompatibleProvider:
    """Configurable provider for OpenAI-compatible chat completion APIs."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self.api_key = _require_configured(api_key, "LLM_API_KEY")
        self.base_url = _normalize_base_url(
            _require_configured(base_url, "LLM_BASE_URL")
        )
        self.model = _require_configured(model, "LLM_MODEL")
        self.transport = transport

    async def complete(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        async with httpx.AsyncClient(timeout=30.0, transport=self.transport) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": messages,
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                },
            )
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return await self.complete(messages, max_tokens, temperature)


def _require_configured(value: str, name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{name} must be configured for openai_compatible provider")
    return normalized


def _normalize_base_url(base_url: str) -> str:
    return base_url.rstrip("/")


def build_provider(
    provider_name: str,
    *,
    kimi_api_key: str | None = None,
    minimax_api_key: str | None = None,
    minimax_group_id: str | None = None,
    llm_api_key: str | None = None,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
    fake_response: str | None = None,
) -> LLMProvider:
    if provider_name in {"fake", "local"}:
        return FakeProvider(response=fake_response or "fake local response")
    if provider_name == "kimi":
        return KimiProvider(
            kimi_api_key if kimi_api_key is not None else settings.kimi_api_key
        )
    if provider_name == "minimax":
        return MiniMaxProvider(
            (
                minimax_api_key
                if minimax_api_key is not None
                else settings.minimax_api_key
            ),
            (
                minimax_group_id
                if minimax_group_id is not None
                else settings.minimax_group_id
            ),
        )
    if provider_name == "openai_compatible":
        return OpenAICompatibleProvider(
            api_key=llm_api_key if llm_api_key is not None else settings.llm_api_key,
            base_url=(
                llm_base_url if llm_base_url is not None else settings.llm_base_url
            ),
            model=llm_model if llm_model is not None else settings.llm_model,
        )
    raise ValueError(f"Unsupported provider: {provider_name}")


class LLMService:
    def __init__(
        self,
        provider: LLMProvider | None = None,
        provider_name: str | None = None,
    ):
        self.provider = (
            provider if provider is not None else self._get_provider(provider_name)
        )

    def _get_provider(self, provider_name: str | None = None) -> LLMProvider:
        return build_provider(provider_name or settings.default_llm_provider)

    async def generate_response(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
        temperature: float = 0.8,
    ) -> str:
        return await self.provider.complete(messages, max_tokens, temperature)
