#!/usr/bin/env python3
"""CLI Chat Tool v2 - 支持等待窗口和分条投放演示"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import httpx

API_BASE = "http://localhost:8000"
USER_ID = "cli_user"
AGENT_ID = "lin_zhixia"


def chunk_display_content(chunk) -> str:
    """Return display text for both legacy string chunks and schema chunks."""
    if isinstance(chunk, dict):
        return chunk.get("content", "")
    return str(chunk)


async def send_message(
    content: str, 
    conversation_id: str = None,
    enable_waiting_window: bool = True,
    enable_split_delivery: bool = True
):
    """Send message to agent"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE}/api/messages",
            json={
                "user_id": USER_ID,
                "agent_id": AGENT_ID,
                "content": content,
                "conversation_id": conversation_id,
                "enable_waiting_window": enable_waiting_window,
                "enable_split_delivery": enable_split_delivery
            },
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()


async def main():
    print("=" * 60)
    print("Mirror World CLI Chat v2")
    print("与林知夏对话")
    print("-" * 60)
    print("功能：")
    print("  • 等待窗口：连续输入时自动合并（3秒）")
    print("  • 分条投放：模拟真人打字节奏")
    print("-" * 60)
    print("命令：")
    print("  quit/q - 退出")
    print("  fast - 切换快速模式（无等待窗口）")
    print("  normal - 切换正常模式（有等待窗口）")
    print("=" * 60)
    
    conversation_id = "1"
    enable_waiting = True
    
    while True:
        mode_indicator = "[等待模式]" if enable_waiting else "[快速模式]"
        user_input = input(f"\n{mode_indicator} 你: ").strip()
        
        if not user_input:
            continue
        
        # 命令处理
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("再见！")
            break
        
        if user_input.lower() == 'fast':
            enable_waiting = False
            print("→ 已切换到快速模式（无等待窗口）")
            continue
        
        if user_input.lower() == 'normal':
            enable_waiting = True
            print("→ 已切换到正常模式（等待窗口3秒）")
            continue
        
        try:
            if enable_waiting:
                print("  [消息已发送，等待3秒...]")
            else:
                print("  [林知夏正在输入...]")
            
            result = await send_message(
                user_input, 
                conversation_id,
                enable_waiting_window=enable_waiting,
                enable_split_delivery=True
            )
            
            # 显示响应
            if result.get("chunks"):
                print(f"\n林知夏:")
                for i, chunk in enumerate(result["chunks"]):
                    if i > 0:
                        await asyncio.sleep(0.5)  # 模拟投放间隔
                    print(f"  {chunk_display_content(chunk)}")
            else:
                print(f"\n林知夏: {result['content']}")
            
        except httpx.HTTPError as e:
            print(f"\n[错误] HTTP: {e}")
        except Exception as e:
            print(f"\n[错误] {e}")


if __name__ == "__main__":
    asyncio.run(main())
