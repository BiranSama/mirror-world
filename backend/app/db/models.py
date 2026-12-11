"""SQLAlchemy ORM Models"""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey
from sqlalchemy.orm import relationship
from app.db.database import Base


def utc_now() -> datetime:
    """Return naive UTC to preserve existing SQLite DateTime storage semantics."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String(50), index=True)
    agent_id = Column(String(50), index=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), index=True)
    sender_type = Column(String(10))
    sender_id = Column(String(50))
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)
    emotion = Column(String(20), nullable=True)
    importance = Column(Float, default=0.5)
    conversation = relationship("Conversation", back_populates="messages")

class AgentState(Base):
    __tablename__ = "agent_states"
    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(String(50), unique=True, index=True)
    current_emotion = Column(String(20), default="neutral")
    energy_level = Column(Float, default=0.7)
    current_activity = Column(String(100), nullable=True)
    last_active = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)
