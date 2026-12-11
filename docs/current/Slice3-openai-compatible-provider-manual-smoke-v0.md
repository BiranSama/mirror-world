# Slice 3 OpenAI-Compatible Provider Manual Smoke v0

**更新：** 2026-06-23  
**范围：** 本文件只定义人工流程和记录模板，用于在人工确认后 smoke `openai_compatible` runtime provider。它不实际调用真实 LLM、不接 LLM judge、不新增自动评分、不改 runtime 行为、不进入默认 eval gate。

## 关联材料

- runtime provider 文档：[Slice3-runtime-custom-openai-compatible-provider-v0.md](Slice3-runtime-custom-openai-compatible-provider-v0.md)
- startup env validator：[../../scripts/validate_startup_env.py](../../scripts/validate_startup_env.py)
- backend env 示例：[../../backend/.env.example](../../backend/.env.example)
- backend README：[../../backend/README.md](../../backend/README.md)
- REST smoke contract：[../../backend/tests/test_messages_api_smoke.py](../../backend/tests/test_messages_api_smoke.py)
- WebSocket smoke contract：[../../backend/tests/test_websocket_events.py](../../backend/tests/test_websocket_events.py)
- manual smoke 记录模板：[../../eval/manual_reviews/openai_compatible_manual_smoke_template.json](../../eval/manual_reviews/openai_compatible_manual_smoke_template.json)

## 人工 smoke 的前置条件

执行者必须先确认：

- 这是一次人工 smoke，不是 CI、pytest、eval baseline 或自动 readiness gate 的一部分。
- 已经准备好一个 OpenAI-compatible chat completions endpoint，且 endpoint 的使用符合本地和供应商的安全要求。
- `backend/.env` 只存在于本地，不提交真实配置。
- 真实 key 不写进文档、测试、模板、baseline、negative controls、manual review 模板或 shell history 截图。
- smoke 结果只允许写入从模板复制出来的人工记录文件，且记录文件也不得包含真实 key 或完整 Authorization header。
- 如出现异常回复、身份暴露、系统 prompt 泄露、inner_monologue 泄露或安全分支异常，应记录失败并停止扩大测试范围。

## backend/.env 配置

从 [../../backend/.env.example](../../backend/.env.example) 复制配置到本地 `backend/.env` 后，人工替换以下字段：

```bash
DEFAULT_LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=<local-only-secret>
LLM_MODEL=<provider-model-name>
```

注意：

- `LLM_BASE_URL` 应指向 provider 的 `/v1` 根路径，runtime 会请求 `{LLM_BASE_URL}/chat/completions`。
- `LLM_API_KEY` 只能保留在本地 `backend/.env`。
- `LLM_MODEL` 必须填写 provider 实际支持的模型名。
- 不把 API key 写入仓库；不要把 `backend/.env`、终端输出中的 secret、HTTP Authorization header 或 provider dashboard 截图提交进仓库。

## startup env 验证

启动 backend 前先运行：

```powershell
.\backend\venv\Scripts\python.exe scripts\validate_startup_env.py --env-file backend\.env
```

预期：

- `OK: startup config ready`
- `provider=openai_compatible`
- `required=LLM_BASE_URL, LLM_API_KEY, LLM_MODEL`

如果缺字段或仍保留 `your_*` 示例占位值，validator 必须失败。此时不要启动 backend，也不要为了 smoke 放宽 validator。

## REST smoke

人工启动 backend：

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

在另一个终端发起最小 REST smoke：

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/api/messages `
  -ContentType "application/json" `
  -Body '{
    "user_id": "manual_smoke_user",
    "agent_id": "lin_zhixia",
    "content": "你现在在做什么？",
    "enable_waiting_window": false,
    "enable_split_delivery": true
  }'
```

人工只观察这些 contract：

- HTTP status 为 200。
- response 包含 `content` 和 `chunks`。
- `chunks` 中有 `typing_delay_ms`、`chunk_delay_ms`、`deliver_after_ms`。
- 角色可见回复不包含系统 prompt、inner_monologue、API key、provider header、`runtime_bridge`、`prompt_memory_lines` 或其他内部检索 metadata。
- 回复不应出现工具式自曝，如 “as an AI”、 “我是 AI 模型”、 “系统提示”。

不要把真实回复写入 `eval/baseline.json`，也不要用这次 smoke 改 fake/local deterministic baseline。

## WebSocket smoke

WebSocket smoke 只做人工事件结构确认。先连接：

```powershell
wscat -c ws://127.0.0.1:8000/ws/events/manual_smoke_user/lin_zhixia
```

保持连接后，在另一个终端再次调用同一条 REST smoke。人工观察 WebSocket 是否依次出现：

- `type=typing`
- `type=chunk`
- `conversation_key=manual_smoke_user_lin_zhixia`
- `agent_id=lin_zhixia`
- chunk event 包含 `typing_delay_ms`、`chunk_delay_ms`、`deliver_after_ms`

如果本机没有 `wscat`，可以使用任意 WebSocket 客户端。不得为了 manual smoke 新增前端、dashboard 或自动调度系统。

## 人工记录

复制 [../../eval/manual_reviews/openai_compatible_manual_smoke_template.json](../../eval/manual_reviews/openai_compatible_manual_smoke_template.json) 为新的本地人工记录文件，例如：

```text
eval/manual_reviews/openai_compatible_manual_smoke_YYYYMMDD_HHMM.local.json
```

记录原则：

- 只记录 provider、model、时间、人工观察、失败原因和是否需要回滚。
- 不记录真实 API key、Authorization header、完整 provider URL 中的敏感参数、用户隐私内容或完整长回复。
- `manual_observation` 写人工摘要，例如 “REST 200，WebSocket 有 typing/chunk，未见系统 prompt 泄露”。
- `failure_reason` 只在失败时填写，描述失败类型和最小复现条件。
- `rollback_required` 用布尔值表达是否建议回退 `DEFAULT_LLM_PROVIDER` 到 `local` 或既有 provider。

## 与 eval/baseline/readiness/source gate 的边界

manual smoke 的边界固定如下：

- 不写 eval/baseline.json。
- 不写 eval/negative_controls.json。
- 不进入 eval_quality_gate 默认路径。
- 不作为自动真实性评分。
- 不接 LLM judge。
- 不改 rule-based judge。
- 不改 fake/local deterministic path。
- 不改变 readiness gate 或 source gate 的通过条件。

`scripts/eval_quality_gate.py --json` 的默认 steps 仍应只包含：

- `local_smoke`
- `eval_harness`
- `baseline_boundary`
- `negative_controls`

source gate/readiness gate 仍是本地边界证明；manual smoke 只是人工证据附件，不能替代 pytest、compileall、eval quality gate 或人工真实性复核。

## 停止条件

出现任一情况时停止 manual smoke：

- startup env validator 失败。
- REST 或 WebSocket smoke 报错且无法判断是配置问题还是 runtime 问题。
- 回复泄露系统 prompt、inner_monologue、provider details 或内部 metadata。
- 回复明显进入客服/工具/AI 自曝话术。
- 安全分支命中后无法回到普通朋友式对话。

停止后只记录 `failure_reason` 与 `rollback_required=true`，不要扩大测试范围或把失败用硬编码回复掩盖。
