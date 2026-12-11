import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.database import Base
from app.models.schemas import MessageResponse
from app.services.agent_service import AgentService


@pytest.mark.asyncio
async def test_generate_response_returns_schema_valid_chunks() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with session_factory() as session:
        service = AgentService(agent_id="lin_zhixia")

        async def fake_generate_response(*args, **kwargs) -> str:
            return (
                "第一段很长很长很长很长很长很长很长很长很长很长"
                "很长很长很长很长很长很长很长很长很长很长"
                "很长很长很长很长很长很长很长很长很长很长。"
                "第二段也很长很长很长很长很长很长很长很长很长很长"
                "很长很长很长很长很长很长很长很长很长很长"
                "很长很长很长很长很长很长很长很长很长很长。"
            )

        service.llm_service.generate_response = fake_generate_response

        result = await service._generate_response(
            user_id="test_user",
            user_message="你好",
            db=session,
            enable_split_delivery=True,
        )

    response = MessageResponse(**result)

    assert response.chunks is not None
    assert len(response.chunks) == 2
    assert response.chunks[0].content.startswith("第一段")
    assert response.chunks[0].chunk_index == 0
    assert response.chunks[0].total_chunks == 2
    assert response.chunks[0].is_final is False
    assert response.chunks[0].typing_delay_ms == 400
    assert response.chunks[0].chunk_delay_ms > 0
    assert response.chunks[0].deliver_after_ms >= (
        response.chunks[0].typing_delay_ms + response.chunks[0].chunk_delay_ms
    )
    assert response.chunks[1].is_final is True
