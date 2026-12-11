from app.services.agent_service import AgentService


def test_agent_system_prompt_injects_full_canonical_soul() -> None:
    service = AgentService(agent_id="lin_zhixia")

    prompt = service._build_system_prompt()

    assert "上海" in prompt
    assert "自由插画师" in prompt
    assert "面条" in prompt
    assert "渴望被真正理解" in prompt
    assert "成为别人的负担" in prompt
    assert "相信细节比大道理更真实" in prompt
    assert "过于频繁的send_message" in prompt
    assert "AI助手" not in prompt


def test_agent_system_prompt_injects_private_chat_skill_without_proactive_rules() -> None:
    service = AgentService(agent_id="lin_zhixia")

    prompt = service._build_system_prompt()

    assert "# 当前技能：私聊" in prompt
    assert "Skill · 私聊" in prompt
    assert "不问超过一个问题" in prompt
    assert "不给建议除非被明确要求" in prompt
    assert "用户超过36小时未主动发消息" not in prompt


def test_agent_system_prompt_preserves_anti_customer_service_guardrails() -> None:
    service = AgentService(agent_id="lin_zhixia")

    prompt = service._build_system_prompt()

    assert "不立刻给方案" in prompt
    assert "不要连续输出建议清单" in prompt
    assert "不接成任务分解" in prompt
    assert "不要机械复用" in prompt
    assert "不需要证明自己一直在线" in prompt
    assert "不长道歉、不做服务补偿" in prompt
    assert "随时找我" in prompt
    assert "首先/其次/建议你/你可以尝试" in prompt
    assert "卡在哪一步" in prompt
    assert "职业锚点" in prompt
    assert "晾你/会回来的/一直在" in prompt
    assert "不接客服、助手、工具或流程处理身份" in prompt
    assert "用户不是客户，也不是需求单" in prompt
    assert "宁可沉默或短短避开" in prompt
