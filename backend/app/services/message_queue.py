"""
Message Queue Service - 等待窗口检测
用户连续输入时，等待3秒再统一处理
"""
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MessageWindow:
    """消息等待窗口"""
    
    def __init__(self, conversation_id: str, wait_seconds: float = 3.0):
        self.conversation_id = conversation_id
        self.wait_seconds = wait_seconds
        self.messages: List[str] = []
        self.futures: List[asyncio.Future] = []
        self.timer_task: Optional[asyncio.Task] = None
        self.callback = None
        
    def add_message(self, content: str):
        """添加消息到窗口"""
        self.messages.append(content)
        logger.debug(f"[Window {self.conversation_id}] Added message, total: {len(self.messages)}")
        
    def get_merged_content(self) -> str:
        """合并所有消息"""
        return "\n".join(self.messages)
        
    def clear(self):
        """清空窗口"""
        self.messages.clear()
        self.futures.clear()


class MessageQueueService:
    """消息队列服务 - 管理所有会话的等待窗口"""
    
    def __init__(self):
        self.windows: Dict[str, MessageWindow] = {}
        
    async def add_message(
        self, 
        conversation_id: str, 
        content: str, 
        callback,
        wait_seconds: float = 3.0
    ) -> Any:
        """
        添加消息到等待窗口
        
        Args:
            conversation_id: 会话ID
            content: 消息内容
            callback: 窗口关闭时的回调函数
            wait_seconds: 等待秒数
        """
        # 获取或创建窗口
        if conversation_id not in self.windows:
            self.windows[conversation_id] = MessageWindow(conversation_id, wait_seconds)
            logger.info(f"[Queue] Created new window for conversation {conversation_id}")
        
        window = self.windows[conversation_id]
        window.callback = callback
        future = asyncio.get_running_loop().create_future()
        window.futures.append(future)
        
        # 取消之前的定时器
        if window.timer_task and not window.timer_task.done():
            window.timer_task.cancel()
            logger.debug(f"[Queue] Cancelled previous timer for {conversation_id}")
        
        # 添加消息
        window.add_message(content)
        
        # 启动新定时器
        window.timer_task = asyncio.create_task(
            self._wait_and_process(conversation_id, wait_seconds)
        )

        return await future
        
    async def _wait_and_process(self, conversation_id: str, wait_seconds: float):
        """等待指定时间后处理消息"""
        window: Optional[MessageWindow] = None
        try:
            await asyncio.sleep(wait_seconds)
            
            window = self.windows.pop(conversation_id, None)
            if not window:
                return
            
            # 合并消息
            merged_content = window.get_merged_content()
            logger.info(f"[Queue] Window closed for {conversation_id}, merged {len(window.messages)} messages")
            
            # 执行回调
            if window.callback:
                result = await window.callback(merged_content)
            else:
                result = None

            for future in window.futures:
                if not future.done():
                    future.set_result(result)
            
            # 清理窗口
            window.clear()
            
        except asyncio.CancelledError:
            logger.debug(f"[Queue] Timer cancelled for {conversation_id}")
        except Exception as e:
            logger.error(f"[Queue] Error processing window {conversation_id}: {e}")
            if not window:
                window = self.windows.pop(conversation_id, None)
            if window:
                for future in window.futures:
                    if not future.done():
                        future.set_exception(e)


# 全局单例
message_queue_service = MessageQueueService()
