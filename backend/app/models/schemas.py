"""Pydantic models for API request/response validation"""
from datetime import datetime
from typing import Optional, List, Dict
from pydantic import BaseModel, ConfigDict, Field


class MessageRequest(BaseModel):
    conversation_id: Optional[str] = None
    agent_id: str = "lin_zhixia"
    content: str = Field(..., min_length=1)
    user_id: str = "test_user"
    enable_waiting_window: bool = True  # 是否启用等待窗口
    enable_split_delivery: bool = True  # 是否启用分条投放


class MessageChunk(BaseModel):
    """单条消息片段"""
    content: str
    chunk_index: int
    total_chunks: int
    is_final: bool
    typing_delay_ms: int
    chunk_delay_ms: int
    deliver_after_ms: int


class MessageResponse(BaseModel):
    """Agent's response to a message"""
    model_config = ConfigDict(from_attributes=True)

    message_id: int
    content: str
    agent_id: str
    created_at: datetime
    conversation_id: int
    emotion: Optional[str] = None
    chunks: Optional[List[MessageChunk]] = None  # 分条投放时使用
    action: Optional[str] = None
    silence_reason: Optional[str] = None
    silence_state: Optional[str] = None
    timing: Optional[Dict[str, int]] = None
    safety_category: Optional[str] = None


class TypingStatus(BaseModel):
    """打字状态"""
    conversation_id: str
    agent_id: str
    is_typing: bool
    timestamp: datetime


class ConversationResponse(BaseModel):
    """Conversation metadata"""
    model_config = ConfigDict(from_attributes=True)

    conversation_id: int
    user_id: str
    agent_id: str
    message_count: int
    created_at: datetime
    updated_at: datetime
