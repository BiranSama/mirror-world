"""Agent service - handles Agent behavior and response generation"""
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import Conversation, Message
from app.services.agent_context_store import AgentContextStore, agent_context_store
from app.services.event_stream import event_stream
from app.services.llm_provider import LLMProvider, LLMService
from app.services.memory_store import MemoryStore, memory_store
from app.services.message_delivery import message_delivery_service
from app.services.message_queue import message_queue_service
from app.utils.soul_parser import load_agent_soul
from engine.actions.registry import ActionRegistry
from engine.authenticity.visible_guardrail import evaluate_private_chat_visible_text
from engine.delivery.timing import TYPING_DELAY_MS, build_delivery_timing, build_silence_timing
from engine.memory.stream import _terms as memory_relevance_terms
from engine.runtime.loop import RuntimeContext, RuntimeLoop
from engine.runtime.thinker import LLMThinker
from engine.scheduler.proactive import (
    ProactiveCandidateInput,
    evaluate_proactive_candidate,
)
from engine.safety.policy import NoopSafetyPolicy, SafetyPolicy
from engine.state.character_state import CharacterState
from engine.suspense.queue import PendingItem, SuspenseQueue
import logging

logger = logging.getLogger(__name__)
safety_policy = NoopSafetyPolicy()
RECENT_RETRIEVAL_HISTORY_MESSAGES = 4
WAITING_WINDOW_SECONDS = 3.0
RETRIEVAL_HISTORY_VISIBLE_SENDERS = {"user", "agent"}
RETRIEVAL_HISTORY_CONTEXT_MARKERS = (
    "它",
    "这个",
    "那个",
    "这件",
    "那件",
    "刚才",
    "上次",
    "后来",
    "继续",
    "还记得",
    "那我",
)
SILENCE_PUBLIC_STATE = "read_no_reply"
SILENCE_FOLLOWUP_DELAY = timedelta(minutes=15)
SILENCE_RECOVERY_PREFIX = "之后可能再回："
SILENCE_RECOVERY_CONTEXT_TTL = timedelta(hours=24)
PROACTIVE_STAY_SILENT_TOKEN = "STAY_SILENT"
PROACTIVE_FORBIDDEN_VISIBLE_TERMS = (
    "好久不见",
    "我一直都在",
    "一直都在",
    "随时找我",
    "提醒你",
    "关心一下",
    "最近怎么样",
    "需要帮助吗",
    "需要帮忙吗",
    "有什么需要",
)
STATE_PRIVATE_SILENCE_AVAILABILITY_MARKERS = (
    "offline",
    "sleep",
    "asleep",
    "deep",
    "busy",
    "unavailable",
    "不在线",
    "睡",
    "忙",
    "画画",
    "工作",
    "赶稿",
)
STATE_PRIVATE_SILENCE_ENERGY_THRESHOLD = 0.15
PROACTIVE_TRIGGER_USER_MESSAGE = (
    "主动触达候选时刻。用户没有刚发消息，也没有向你提问。"
    f"如果此刻不该打扰，只输出 {PROACTIVE_STAY_SILENT_TOKEN}；"
    "如果真的有一句像林知夏会发出去的话，只输出消息正文，不解释规则。"
)


class AgentService:
    def __init__(
        self,
        agent_id: str = "lin_zhixia",
        memory_store: MemoryStore | None = None,
        character_state: CharacterState | None = None,
        suspense_queue: SuspenseQueue | None = None,
        context_store: AgentContextStore | None = None,
        safety_policy: SafetyPolicy | None = None,
        llm_provider: LLMProvider | None = None,
        llm_service: LLMService | None = None,
    ):
        self.agent_id = agent_id
        store = memory_store if memory_store is not None else globals()["memory_store"]
        self.memory_stream = store.for_agent(agent_id)
        context = context_store if context_store is not None else globals()["agent_context_store"]
        self.character_state = character_state or context.state_for_agent(agent_id)
        self.suspense_queue = suspense_queue or context.suspense_for_agent(agent_id)
        self.safety_policy = safety_policy or globals()["safety_policy"]
        self.llm_service = llm_service if llm_service is not None else LLMService(provider=llm_provider)
        self.soul_data = load_agent_soul(agent_id)
        self.registry = ActionRegistry.with_builtin_tools()
        self.thinker = LLMThinker(self.llm_service)
        self.runtime_loop = RuntimeLoop(thinker=self.thinker, registry=self.registry)

    async def process_message(
        self, 
        user_id: str, 
        user_message: str, 
        db: AsyncSession, 
        conversation_id: Optional[int] = None,
        enable_waiting_window: bool = True,
        enable_split_delivery: bool = True
    ) -> Dict:
        """
        Process user message and generate agent response
        
        Args:
            user_id: 用户ID
            user_message: 用户消息
            db: 数据库会话
            conversation_id: 会话ID
            enable_waiting_window: 启用等待窗口
            enable_split_delivery: 启用分条投放
        """
        conv_key = f"{user_id}_{self.agent_id}"
        
        # 如果启用等待窗口，加入队列
        if enable_waiting_window:
            logger.info(f"[Agent] Message queued for waiting window: {conv_key}")
            waiting_window_ms = int(WAITING_WINDOW_SECONDS * 1000)
            if (
                conv_key not in message_queue_service.windows
                and _private_chat_state_silence_reason(self.character_state) is None
            ):
                await self._publish_typing_event(
                    conversation_key=conv_key,
                    source="waiting_window",
                    timing={
                        "delay_ms": TYPING_DELAY_MS,
                        "waiting_window_ms": waiting_window_ms,
                    },
                )
            
            # 添加到等待窗口，3秒后处理
            async def process_callback(merged_content: str):
                return await self._generate_response(
                    user_id,
                    merged_content,
                    db,
                    conversation_id,
                    enable_split_delivery,
                    publish_typing_event=False,
                    delivery_start_offset_ms=waiting_window_ms,
                )
            
            return await message_queue_service.add_message(
                conversation_id=conv_key,
                content=user_message,
                callback=process_callback,
                wait_seconds=WAITING_WINDOW_SECONDS,
            )
        else:
            # 不启用等待窗口，直接处理
            return await self._generate_response(
                user_id, user_message, db, conversation_id, enable_split_delivery
            )

    async def generate_proactive_touch(
        self,
        user_id: str,
        db: AsyncSession,
        conversation_id: Optional[int] = None,
        now: datetime | None = None,
        allow_send: bool = False,
        enable_split_delivery: bool = True,
    ) -> Dict:
        """Evaluate and optionally send a low-frequency proactive private touch.

        This method is intentionally opt-in. Normal private chat never calls it,
        and a passed gate still defaults to silence unless the caller explicitly
        allows a visible send after its own scheduler/dogfood decision.
        """
        now = now or datetime.now(timezone.utc)
        conversation = await self._find_existing_conversation(
            db=db,
            user_id=user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            return self._proactive_silence_result(
                user_id=user_id,
                conversation_id=None,
                now=now,
                reason="no_existing_conversation",
            )

        latest_user_message = await self._latest_message(
            db=db,
            conversation_id=conversation.id,
            sender_type="user",
        )
        latest_agent_message = await self._latest_message(
            db=db,
            conversation_id=conversation.id,
            sender_type="agent",
        )
        proactive_decision = evaluate_proactive_candidate(
            ProactiveCandidateInput(
                agent_id=self.agent_id,
                user_id=user_id,
                now=now,
                latest_user_message_at=(
                    latest_user_message.created_at if latest_user_message else None
                ),
                latest_agent_message_at=(
                    latest_agent_message.created_at if latest_agent_message else None
                ),
                pending_weight=self._proactive_pending_weight(
                    user_id=user_id,
                    now=now,
                ),
                state_openness=_character_state_proactive_openness(
                    self.character_state
                ),
            )
        )
        proactive_evaluation = proactive_decision.to_dict()
        if not proactive_decision.should_prompt:
            return self._proactive_silence_result(
                user_id=user_id,
                conversation_id=conversation.id,
                now=now,
                reason=proactive_decision.reason,
                proactive_evaluation=proactive_evaluation,
            )

        if not allow_send:
            return self._proactive_silence_result(
                user_id=user_id,
                conversation_id=conversation.id,
                now=now,
                reason="default_silence",
                proactive_evaluation=proactive_evaluation,
            )

        history = await self._get_conversation_history(db, conversation.id)
        prompt_messages = self._build_proactive_prompt(
            history=history,
            user_id=user_id,
            now=now,
        )
        agent_response = (
            await self.llm_service.generate_response(prompt_messages)
        ).strip()

        if _is_proactive_silence_response(agent_response):
            return self._proactive_silence_result(
                user_id=user_id,
                conversation_id=conversation.id,
                now=now,
                reason="model_stay_silent",
                proactive_evaluation=proactive_evaluation,
            )

        if _contains_proactive_forbidden_visible_term(agent_response):
            return self._proactive_silence_result(
                user_id=user_id,
                conversation_id=conversation.id,
                now=now,
                reason="guardrail_blocked",
                proactive_evaluation=proactive_evaluation,
            )

        chunks = message_delivery_service.plan_message(
            agent_response,
            enable_split=enable_split_delivery,
        )
        conversation_key = f"{user_id}_{self.agent_id}"
        await event_stream.publish(
            conversation_key,
            {
                "type": "typing",
                "conversation_key": conversation_key,
                "agent_id": self.agent_id,
                "source": "proactive",
                "is_typing": True,
                "timing": {"delay_ms": TYPING_DELAY_MS},
            },
        )
        for chunk in chunks:
            await event_stream.publish(
                conversation_key,
                {
                    "type": "chunk",
                    "conversation_key": conversation_key,
                    "agent_id": self.agent_id,
                    "source": "proactive",
                    **chunk,
                },
            )

        agent_msg = Message(
            conversation_id=conversation.id,
            sender_type="agent",
            sender_id=self.agent_id,
            content=agent_response,
        )
        db.add(agent_msg)
        self.memory_stream.append_episodic(
            subject_id=user_id,
            content=f"林知夏主动发了一句：{agent_response}",
            importance=0.4,
        )
        await db.commit()

        return {
            "message_id": agent_msg.id,
            "content": agent_response,
            "chunks": chunks,
            "agent_id": self.agent_id,
            "created_at": agent_msg.created_at,
            "conversation_id": conversation.id,
            "action": "proactive_message",
            "proactive_evaluation": proactive_evaluation,
        }

    async def _generate_response(
        self,
        user_id: str,
        user_message: str,
        db: AsyncSession,
        conversation_id: Optional[int] = None,
        enable_split_delivery: bool = True,
        publish_typing_event: bool = True,
        delivery_start_offset_ms: int = 0,
    ) -> Dict:
        """生成Agent响应"""
        
        # Get or create conversation
        if conversation_id:
            result = await db.execute(
                select(Conversation).where(Conversation.id == conversation_id)
            )
            conversation = result.scalar_one_or_none()
        else:
            conversation = None

        if not conversation:
            conversation = Conversation(user_id=user_id, agent_id=self.agent_id)
            db.add(conversation)
            await db.flush()

        # Save user message
        user_msg = Message(
            conversation_id=conversation.id,
            sender_type="user",
            sender_id=user_id,
            content=user_message
        )
        db.add(user_msg)
        await db.flush()
        self.memory_stream.append_episodic(
            subject_id=user_id,
            content=f"用户说：{user_message}",
            importance=0.5,
        )

        safety_decision = self.safety_policy.evaluate(user_message)
        if safety_decision.triggered:
            agent_response = safety_decision.response
            self.memory_stream.append_episodic(
                subject_id=user_id,
                content=f"林知夏刚才认真接住了这句话：{agent_response}",
                importance=0.8,
            )
            chunks = message_delivery_service.plan_message(
                agent_response,
                enable_split=enable_split_delivery,
                initial_delay_ms=delivery_start_offset_ms,
            )
            conversation_key = f"{user_id}_{self.agent_id}"
            if publish_typing_event:
                await self._publish_typing_event(conversation_key=conversation_key)
            for chunk in chunks:
                await event_stream.publish(
                    conversation_key,
                    {
                        "type": "chunk",
                        "conversation_key": conversation_key,
                        "agent_id": self.agent_id,
                        **chunk,
                    },
                )

            agent_msg = Message(
                conversation_id=conversation.id,
                sender_type="agent",
                sender_id=self.agent_id,
                content=agent_response,
            )
            db.add(agent_msg)
            await db.commit()
            self._resolve_silence_recovery_items(user_id)

            return {
                "message_id": agent_msg.id,
                "content": agent_response,
                "chunks": chunks,
                "agent_id": self.agent_id,
                "created_at": agent_msg.created_at,
                "conversation_id": conversation.id,
                "action": "safety_response",
                "safety_category": safety_decision.category,
            }

        state_silence_reason = _private_chat_state_silence_reason(self.character_state)
        if state_silence_reason is not None:
            logger.info(
                "[Agent] State gated private reply to silence: %s",
                state_silence_reason,
            )
            conversation_key = f"{user_id}_{self.agent_id}"
            silence_timing = build_silence_timing(
                initial_delay_ms=delivery_start_offset_ms,
            )
            silence_state = SILENCE_PUBLIC_STATE
            self.suspense_queue.set_pending(
                subject_id=user_id,
                content=f"之后可能再回：{user_message}",
                trigger_at=datetime.now(timezone.utc) + SILENCE_FOLLOWUP_DELAY,
                weight=0.5,
            )
            await event_stream.publish(
                conversation_key,
                {
                    "type": "silence",
                    "conversation_key": conversation_key,
                    "agent_id": self.agent_id,
                    "silence_state": silence_state,
                    "timing": silence_timing,
                },
            )
            self.memory_stream.append_episodic(
                subject_id=user_id,
                content=f"林知夏选择沉默：{silence_state}",
                importance=0.4,
            )
            await db.commit()
            return {
                "message_id": 0,
                "content": "",
                "chunks": [],
                "agent_id": self.agent_id,
                "created_at": user_msg.created_at,
                "conversation_id": conversation.id,
                "action": "stay_silent",
                "silence_state": silence_state,
                "timing": silence_timing,
            }

        # Get conversation history
        history = await self._get_conversation_history(db, conversation.id)

        # Build prompt
        prompt_messages = self._build_prompt(history, user_message, user_id=user_id)

        # Generate runtime decision
        logger.info(f"[Agent] Generating response for conversation {conversation.id}")
        conversation_key = f"{user_id}_{self.agent_id}"
        runtime_result = await self.runtime_loop.on_trigger(
            RuntimeContext(
                user_id=user_id,
                agent_id=self.agent_id,
                user_message=user_message,
                prompt_messages=prompt_messages,
            )
        )
        visible_event = runtime_result.visible_events[0] if runtime_result.visible_events else {
            "type": "silence",
            "reason": "no_action",
            "visible": True,
        }

        if visible_event["type"] == "silence":
            silence_timing = build_silence_timing(
                initial_delay_ms=delivery_start_offset_ms,
            )
            silence_state = SILENCE_PUBLIC_STATE
            self.suspense_queue.set_pending(
                subject_id=user_id,
                content=f"之后可能再回：{user_message}",
                trigger_at=datetime.now(timezone.utc) + SILENCE_FOLLOWUP_DELAY,
                weight=0.5,
            )
            await event_stream.publish(
                conversation_key,
                {
                    "type": "silence",
                    "conversation_key": conversation_key,
                    "agent_id": self.agent_id,
                    "silence_state": silence_state,
                    "timing": silence_timing,
                },
            )
            self.memory_stream.append_episodic(
                subject_id=user_id,
                content=f"林知夏选择沉默：{silence_state}",
                importance=0.4,
            )
            await db.commit()
            return {
                "message_id": 0,
                "content": "",
                "chunks": [],
                "agent_id": self.agent_id,
                "created_at": user_msg.created_at,
                "conversation_id": conversation.id,
                "action": "stay_silent",
                "silence_state": silence_state,
                "timing": silence_timing,
            }

        agent_response = visible_event["content"]
        visible_guardrail_decision = evaluate_private_chat_visible_text(agent_response)
        if visible_guardrail_decision.blocked:
            logger.info(
                "[Agent] Blocked fake-feeling visible text before delivery: %s",
                visible_guardrail_decision.reason,
            )
            silence_timing = build_silence_timing(
                initial_delay_ms=delivery_start_offset_ms,
            )
            silence_state = SILENCE_PUBLIC_STATE
            self.suspense_queue.set_pending(
                subject_id=user_id,
                content=f"之后可能再回：{user_message}",
                trigger_at=datetime.now(timezone.utc) + SILENCE_FOLLOWUP_DELAY,
                weight=0.5,
            )
            await event_stream.publish(
                conversation_key,
                {
                    "type": "silence",
                    "conversation_key": conversation_key,
                    "agent_id": self.agent_id,
                    "silence_state": silence_state,
                    "timing": silence_timing,
                },
            )
            self.memory_stream.append_episodic(
                subject_id=user_id,
                content=f"林知夏选择沉默：{silence_state}",
                importance=0.4,
            )
            await db.commit()
            return {
                "message_id": 0,
                "content": "",
                "chunks": [],
                "agent_id": self.agent_id,
                "created_at": user_msg.created_at,
                "conversation_id": conversation.id,
                "action": "stay_silent",
                "silence_state": silence_state,
                "timing": silence_timing,
            }

        self.memory_stream.append_episodic(
            subject_id=user_id,
            content=f"林知夏回复：{agent_response}",
            importance=0.5,
        )

        chunks = message_delivery_service.plan_message(
            agent_response,
            enable_split=enable_split_delivery,
            initial_delay_ms=delivery_start_offset_ms,
        )
        if publish_typing_event:
            await self._publish_typing_event(conversation_key=conversation_key)

        logger.info(f"[Agent] Response split into {len(chunks)} chunks")
        for chunk in chunks:
            await event_stream.publish(
                conversation_key,
                {
                    "type": "chunk",
                    "conversation_key": conversation_key,
                    "agent_id": self.agent_id,
                    **chunk,
                },
            )

        # Save agent message
        agent_msg = Message(
            conversation_id=conversation.id,
            sender_type="agent",
            sender_id=self.agent_id,
            content=agent_response
        )
        db.add(agent_msg)
        await db.commit()
        self._resolve_silence_recovery_items(user_id)

        return {
            "message_id": agent_msg.id,
            "content": agent_response,
            "chunks": chunks,
            "agent_id": self.agent_id,
            "created_at": agent_msg.created_at,
            "conversation_id": conversation.id,
            "action": "send_message",
        }

    async def _get_conversation_history(
        self, db: AsyncSession, conversation_id: int, limit: int = 10
    ) -> List[Message]:
        """Get recent conversation history"""
        result = await db.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        return list(reversed(messages))

    async def _find_existing_conversation(
        self,
        db: AsyncSession,
        user_id: str,
        conversation_id: Optional[int] = None,
    ) -> Conversation | None:
        if conversation_id:
            result = await db.execute(
                select(Conversation).where(
                    Conversation.id == conversation_id,
                    Conversation.user_id == user_id,
                    Conversation.agent_id == self.agent_id,
                )
            )
            return result.scalar_one_or_none()

        result = await db.execute(
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.agent_id == self.agent_id,
            )
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def _latest_message(
        self,
        db: AsyncSession,
        conversation_id: int,
        sender_type: str | None = None,
    ) -> Message | None:
        statement = select(Message).where(Message.conversation_id == conversation_id)
        if sender_type is not None:
            statement = statement.where(Message.sender_type == sender_type)
        result = await db.execute(
            statement.order_by(Message.created_at.desc(), Message.id.desc()).limit(1)
        )
        return result.scalar_one_or_none()

    def _build_prompt(
        self,
        history: List[Message],
        current_message: str,
        user_id: str,
        now: datetime | None = None,
    ) -> List[Dict[str, str]]:
        """Build prompt with soul definition and conversation history"""
        messages = []

        # System prompt with soul
        retrieval_query = self._build_memory_retrieval_query(
            history=history,
            current_message=current_message,
        )
        relevant_memories = self.memory_stream.retrieve(
            query=retrieval_query,
            subject_id=user_id,
            limit=3,
            min_relevance=0.01,
        )
        due_pending_items = [
            item
            for item in self.suspense_queue.list_due(now=now, subject_id=user_id)
            if not item.content.startswith(SILENCE_RECOVERY_PREFIX)
        ]
        silence_recovery_items = self._silence_recovery_items(
            user_id=user_id,
            now=now,
        )
        system_prompt = self._build_system_prompt(
            relevant_memories=relevant_memories,
            character_state=self.character_state,
            pending_items=due_pending_items,
            silence_recovery_items=silence_recovery_items,
        )
        messages.append({"role": "system", "content": system_prompt})

        # Conversation history
        prompt_history = list(history)
        if (
            prompt_history
            and prompt_history[-1].sender_type == "user"
            and prompt_history[-1].content.strip() == current_message.strip()
        ):
            prompt_history = prompt_history[:-1]

        for msg in prompt_history[-10:]:  # Last 10 messages before the current turn
            role = "user" if msg.sender_type == "user" else "assistant"
            messages.append({"role": role, "content": msg.content})

        # Current message
        messages.append({"role": "user", "content": current_message})

        return messages

    def _build_proactive_prompt(
        self,
        history: List[Message],
        user_id: str,
        now: datetime | None = None,
    ) -> List[Dict[str, str]]:
        """Build a prompt for an explicit proactive-touch evaluation."""
        now = now or datetime.now(timezone.utc)
        retrieval_query = "\n".join(
            message.content.strip()
            for message in history[-RECENT_RETRIEVAL_HISTORY_MESSAGES:]
            if message.content and message.content.strip()
        )
        relevant_memories = self.memory_stream.retrieve(
            query=retrieval_query or "主动触达",
            subject_id=user_id,
            limit=3,
            min_relevance=0.01,
        )
        system_prompt = self._build_system_prompt(
            relevant_memories=relevant_memories,
            character_state=self.character_state,
            pending_items=self.suspense_queue.list_due(now=now, subject_id=user_id),
            skill_names=("chat", "proactive"),
            proactive_context=True,
        )
        messages = [{"role": "system", "content": system_prompt}]
        for message in history[-10:]:
            role = "user" if message.sender_type == "user" else "assistant"
            messages.append({"role": role, "content": message.content})
        messages.append({"role": "user", "content": PROACTIVE_TRIGGER_USER_MESSAGE})
        return messages

    def _build_memory_retrieval_query(
        self,
        history: List[Message],
        current_message: str,
    ) -> str:
        recent_history = self._recent_visible_history_for_retrieval(
            history=history,
            current_message=current_message,
        )
        if not self._should_use_recent_history_for_retrieval(
            current_message=current_message,
            recent_history=recent_history,
        ):
            recent_history = []
        query_parts = [
            current_message,
            *[
                message.content.strip()
                for message in recent_history
                if message.content.strip()
            ],
        ]
        return "\n".join(part for part in query_parts if part)

    def _recent_visible_history_for_retrieval(
        self,
        history: List[Message],
        current_message: str,
    ) -> List[Message]:
        visible_history = [
            message
            for message in history
            if message.sender_type in RETRIEVAL_HISTORY_VISIBLE_SENDERS
            and message.content
            and message.content.strip()
        ]
        if (
            visible_history
            and visible_history[-1].sender_type == "user"
            and visible_history[-1].content.strip() == current_message.strip()
        ):
            visible_history = visible_history[:-1]
        return visible_history[-RECENT_RETRIEVAL_HISTORY_MESSAGES:]

    def _should_use_recent_history_for_retrieval(
        self,
        current_message: str,
        recent_history: List[Message],
    ) -> bool:
        if not recent_history:
            return False
        normalized_message = current_message.strip()
        if not normalized_message:
            return False
        if any(marker in normalized_message for marker in RETRIEVAL_HISTORY_CONTEXT_MARKERS):
            return True
        return not memory_relevance_terms(normalized_message)

    def _silence_recovery_items(
        self,
        user_id: str,
        now: datetime | None = None,
    ) -> list[PendingItem]:
        now = now or datetime.now(timezone.utc)
        items = []
        for item in self.suspense_queue.list_unresolved(subject_id=user_id):
            if not item.content.startswith(SILENCE_RECOVERY_PREFIX):
                continue
            if _age_since(item.created_at, now) > SILENCE_RECOVERY_CONTEXT_TTL:
                continue
            items.append(item)
        return items[-1:]

    def _resolve_silence_recovery_items(self, user_id: str) -> None:
        for item in self.suspense_queue.list_unresolved(subject_id=user_id):
            if item.content.startswith(SILENCE_RECOVERY_PREFIX):
                self.suspense_queue.mark_resolved(item.id)

    async def _publish_typing_event(
        self,
        conversation_key: str,
        source: str | None = None,
        timing: dict[str, int] | None = None,
    ) -> None:
        event = {
            "type": "typing",
            "conversation_key": conversation_key,
            "agent_id": self.agent_id,
            "is_typing": True,
            "timing": timing or {"delay_ms": TYPING_DELAY_MS},
        }
        if source is not None:
            event["source"] = source
        await event_stream.publish(conversation_key, event)

    def _proactive_pending_weight(self, user_id: str, now: datetime) -> float:
        due_items = [
            item
            for item in self.suspense_queue.list_due(now=now, subject_id=user_id)
            if not item.content.startswith(SILENCE_RECOVERY_PREFIX)
        ]
        return max((item.weight for item in due_items), default=0.0)

    @staticmethod
    def _build_message_chunks(chunks: List[str]) -> List[Dict]:
        timing = build_delivery_timing(chunks)
        total_chunks = len(chunks)
        return [
            {
                "content": chunk,
                "chunk_index": index,
                "total_chunks": total_chunks,
                "is_final": index == total_chunks - 1,
                **timing["chunks"][index],
            }
            for index, chunk in enumerate(chunks)
        ]

    def _build_system_prompt(
        self,
        relevant_memories=None,
        character_state: CharacterState | None = None,
        pending_items: list[PendingItem] | None = None,
        silence_recovery_items: list[PendingItem] | None = None,
        skill_names: tuple[str, ...] = ("chat",),
        proactive_context: bool = False,
    ) -> str:
        """Build system prompt from soul definition"""
        soul = self.soul_data

        raw_soul = soul.get("raw_content", "")
        skill_block = ""
        skill_labels = {
            "chat": "私聊",
            "proactive": "主动触达",
        }
        for skill_name in skill_names:
            skill = soul.get("skills", {}).get(skill_name, "")
            if skill:
                skill_block += f"""

# 当前技能：{skill_labels.get(skill_name, skill_name)}
{skill}"""

        proactive_context_block = ""
        if proactive_context:
            proactive_context_block = f"""

# 主动触达上下文
- 这不是用户刚发来的消息；没有任何新消息需要回应。
- 沉默是默认选项，不要为了显得关心而打扰。
- 如果要发，只发一个像她生活里自然冒出来的小片段，不做提醒、问候巡检或服务式关怀。
- 如果没有真的想说的话，输出 {PROACTIVE_STAY_SILENT_TOKEN}。"""

        state_block = ""
        if character_state is not None:
            state_lines = "\n".join(f"- {line}" for line in character_state.to_prompt_lines())
            state_block = f"""

# 当前状态
{state_lines}"""

        memory_block = ""
        if relevant_memories:
            memory_lines = "\n".join(
                f"- 记忆 {index}（独立事实）：{memory.content}"
                for index, memory in enumerate(relevant_memories, start=1)
            )
            memory_block = f"""

# 相关记忆
{memory_lines}"""

        pending_block = ""
        if pending_items:
            pending_lines = "\n".join(f"- {item.to_prompt_line()}" for item in pending_items)
            pending_block = f"""

# 悬而未决
{pending_lines}"""

        silence_recovery_block = ""
        if silence_recovery_items:
            recovery_lines = "\n".join(
                f"- 刚才她选择了已读不回/晚回，没接住这句："
                f"{_strip_silence_recovery_prefix(item.content)}"
                for item in silence_recovery_items
            )
            silence_recovery_block = f"""

# 刚才的节奏
{recovery_lines}
- 如果现在回复，可以短短承认刚才没接住和自己的状态；不要长道歉、服务补偿，或承诺一直在线。"""

        prompt = f"""你是{soul.get('name', '林知夏')}。

# 角色档案
{raw_soul}
{skill_block}
{state_block}
{memory_block}
{pending_block}
{silence_recovery_block}
{proactive_context_block}

# 对话硬约束
- 回复简短自然（1-3句话为主）
- 不说教、不过度热情
- 像真实朋友一样对话
- 有情绪和状态的波动
- 不暴露模型、系统或工具身份
- 不接客服、助手、工具或流程处理身份；用户不是客户，也不是需求单
- 如果回复会变成服务话术、方案流程或身份自证，宁可沉默或短短避开

只根据上面的角色档案说话。"""

        return prompt

    def _proactive_silence_result(
        self,
        user_id: str,
        conversation_id: int | None,
        now: datetime,
        reason: str,
        proactive_evaluation: dict | None = None,
    ) -> Dict:
        result = {
            "message_id": 0,
            "content": "",
            "chunks": [],
            "agent_id": self.agent_id,
            "created_at": now,
            "conversation_id": conversation_id,
            "action": "stay_silent",
            "reason": reason,
            "source": "proactive",
            "user_id": user_id,
        }
        if proactive_evaluation is not None:
            result["proactive_evaluation"] = proactive_evaluation
        return result


def _age_since(start: datetime, now: datetime) -> timedelta:
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now - start


def _character_state_proactive_openness(character_state: CharacterState) -> float:
    availability = character_state.availability.lower()
    if any(marker in availability for marker in ("offline", "sleep", "busy", "deep")):
        return 0.05
    return max(0.0, min(1.0, character_state.energy))


def _private_chat_state_silence_reason(character_state: CharacterState) -> str | None:
    availability = character_state.availability.lower()
    if any(
        marker in availability
        for marker in STATE_PRIVATE_SILENCE_AVAILABILITY_MARKERS
    ):
        return "unavailable_state"
    if character_state.energy <= STATE_PRIVATE_SILENCE_ENERGY_THRESHOLD:
        return "low_energy_state"
    return None


def _strip_silence_recovery_prefix(content: str) -> str:
    if content.startswith(SILENCE_RECOVERY_PREFIX):
        return content[len(SILENCE_RECOVERY_PREFIX):]
    return content


def _is_proactive_silence_response(content: str) -> bool:
    normalized = content.strip().upper()
    return not normalized or normalized == PROACTIVE_STAY_SILENT_TOKEN


def _contains_proactive_forbidden_visible_term(content: str) -> bool:
    return any(term in content for term in PROACTIVE_FORBIDDEN_VISIBLE_TERMS)
