import pytest

from engine.runtime.loop import RuntimeContext
from engine.runtime.thinker import LLMThinker


class RecordingLLMService:
    def __init__(self) -> None:
        self.calls = []

    async def generate_response(self, messages, max_tokens=500, temperature=0.8):
        self.calls.append(
            {
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
        )
        return "thinker reply"


@pytest.mark.asyncio
async def test_llm_thinker_calls_service_with_prompt_messages() -> None:
    service = RecordingLLMService()
    messages = [
        {"role": "system", "content": "system"},
        {"role": "user", "content": "hello"},
    ]

    decision = await LLMThinker(service).decide(
        RuntimeContext(
            user_id="user-1",
            agent_id="lin_zhixia",
            user_message="hello",
            prompt_messages=messages,
        )
    )

    assert service.calls == [
        {
            "messages": messages,
            "max_tokens": 500,
            "temperature": 0.8,
        }
    ]
    assert decision.inner_monologue == ""
    assert len(decision.actions) == 1
    assert decision.actions[0].name == "send_message"
    assert decision.actions[0].args == {
        "content": "thinker reply",
        "agent_id": "lin_zhixia",
    }
