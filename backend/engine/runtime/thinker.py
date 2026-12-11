"""Thinker implementations for two-step runtime decisions."""

from engine.actions.registry import Action
from engine.runtime.loop import RuntimeContext, ThinkerDecision


class LLMThinker:
    def __init__(self, llm_service) -> None:
        self._llm_service = llm_service

    async def decide(self, context: RuntimeContext) -> ThinkerDecision:
        response = await self._llm_service.generate_response(context.prompt_messages)
        return ThinkerDecision(
            inner_monologue="",
            actions=[
                Action(
                    name="send_message",
                    args={"content": response, "agent_id": context.agent_id},
                )
            ],
        )
