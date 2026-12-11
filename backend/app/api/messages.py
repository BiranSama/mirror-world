"""Message API routes"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_db
from app.models.schemas import MessageRequest, MessageResponse
from app.services.agent_service import AgentService
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.post("", response_model=MessageResponse)
async def send_message(request: MessageRequest, db: AsyncSession = Depends(get_db)):
    """Send a message to an agent"""
    try:
        agent_service = AgentService(agent_id=request.agent_id)
        
        conversation_id = int(request.conversation_id) if request.conversation_id else None
        
        result = await agent_service.process_message(
            user_id=request.user_id,
            user_message=request.content,
            db=db,
            conversation_id=conversation_id,
            enable_waiting_window=request.enable_waiting_window,
            enable_split_delivery=request.enable_split_delivery
        )
        
        return MessageResponse(**result)
    
    except Exception as e:
        logger.error(f"[API] Error processing message: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
