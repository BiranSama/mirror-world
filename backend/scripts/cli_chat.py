#!/usr/bin/env python3
"""CLI Chat Tool - Test conversation with Agent"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import httpx

API_BASE = "http://localhost:8000"
USER_ID = "cli_user"
AGENT_ID = "lin_zhixia"

async def send_message(content: str, conversation_id: str = None):
    """Send message to agent"""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{API_BASE}/api/messages",
            json={
                "user_id": USER_ID,
                "agent_id": AGENT_ID,
                "content": content,
                "conversation_id": conversation_id
            },
            timeout=30.0
        )
        response.raise_for_status()
        return response.json()

async def main():
    print("=" * 50)
    print("Mirror World CLI Chat")
    print("与林知夏对话（输入 'quit' 退出）")
    print("=" * 50)
    
    conversation_id = None
    
    while True:
        user_input = input("\n你: ").strip()
        
        if not user_input:
            continue
        
        if user_input.lower() in ['quit', 'exit', 'q']:
            print("再见！")
            break
        
        try:
            print("林知夏正在输入...")
            result = await send_message(user_input, conversation_id)
            
            if not conversation_id and result.get("message_id"):
                conversation_id = "1"  # Simple assumption
            
            print(f"\n林知夏: {result['content']}")
            
        except httpx.HTTPError as e:
            print(f"\n[错误] {e}")
        except Exception as e:
            print(f"\n[错误] {e}")

if __name__ == "__main__":
    asyncio.run(main())
