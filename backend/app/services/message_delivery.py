"""
Message Delivery Service - 分条投放
模拟真人打字节奏，分条发送消息
"""
import asyncio
import re
from typing import List, Callable, Optional
import logging

from engine.delivery.timing import build_delivery_timing, chunk_delay_ms

logger = logging.getLogger(__name__)


class MessageDeliveryService:
    """消息投放服务"""
    
    @staticmethod
    def split_message(content: str, max_length: int = 100) -> List[str]:
        """
        智能分割消息
        优先按标点符号分割，保持语义完整
        """
        if len(content) <= max_length:
            return [content]
        
        # 按句子分割（中英文标点）
        sentences = re.split(r'([。！？!?\.…\n]+)', content)
        
        chunks = []
        current_chunk = ""
        
        for i in range(0, len(sentences), 2):
            sentence = sentences[i]
            punctuation = sentences[i + 1] if i + 1 < len(sentences) else ""
            
            segment = sentence + punctuation
            
            if len(current_chunk) + len(segment) <= max_length:
                current_chunk += segment
            else:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = segment
        
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks if chunks else [content]
    
    @staticmethod
    def calculate_delay(text: str, base_delay: float = 0.8, char_delay: float = 0.05) -> float:
        """
        计算发送延迟（模拟打字速度）
        
        Args:
            text: 文本内容
            base_delay: 基础延迟（秒）
            char_delay: 每个字符的延迟
        
        Returns:
            延迟时间（秒）
        """
        return chunk_delay_ms(text) / 1000

    def plan_message(
        self,
        content: str,
        enable_split: bool = True,
        initial_delay_ms: int = 0,
    ) -> List[dict]:
        raw_chunks = self.split_message(content) if enable_split else [content]
        timing = build_delivery_timing(raw_chunks, initial_delay_ms=initial_delay_ms)
        total_chunks = len(raw_chunks)

        return [
            {
                "content": chunk,
                "chunk_index": index,
                "total_chunks": total_chunks,
                "is_final": index == total_chunks - 1,
                **timing["chunks"][index],
            }
            for index, chunk in enumerate(raw_chunks)
        ]
    
    async def deliver_message(
        self,
        content: str,
        on_typing_start: Optional[Callable] = None,
        on_chunk_ready: Optional[Callable[[str], None]] = None,
        on_complete: Optional[Callable] = None,
        enable_split: bool = True
    ):
        """
        投放消息（分条 + 延迟）
        
        Args:
            content: 完整消息内容
            on_typing_start: 开始打字回调
            on_chunk_ready: 每条消息准备好的回调
            on_complete: 全部完成回调
            enable_split: 是否启用分条投放
        """
        try:
            # 触发"正在输入"状态
            if on_typing_start:
                await on_typing_start()
            
            # 分割消息并计算节奏
            chunks = self.plan_message(content, enable_split=enable_split)
            
            logger.info(f"[Delivery] Delivering {len(chunks)} chunk(s)")
            
            # 逐条投放
            for i, chunk in enumerate(chunks):
                delay = chunk["chunk_delay_ms"] / 1000
                
                # 模拟打字延迟
                await asyncio.sleep(delay)
                
                # 发送这一条
                if on_chunk_ready:
                    await on_chunk_ready(chunk["content"])
                
                logger.debug(f"[Delivery] Chunk {i+1}/{len(chunks)} delivered after {delay:.2f}s")
                
                # 条与条之间的间隔
                if i < len(chunks) - 1:
                    await asyncio.sleep(0.3)
            
            # 完成回调
            if on_complete:
                await on_complete()
            
            logger.info(f"[Delivery] All chunks delivered")
            
        except Exception as e:
            logger.error(f"[Delivery] Error: {e}")
            raise


# 全局单例
message_delivery_service = MessageDeliveryService()
