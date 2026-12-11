# Slice 1 发布前检查清单

**适用范围：** Slice 1 单角色可信度内核。该清单只验证本地 deterministic 后端、评测与文档入口，不要求真实 API key。

## 必跑命令

从仓库根目录运行 local smoke：

```powershell
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
```

从 `backend/` 目录运行完整后端测试：

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -q
```

从 `backend/` 目录运行 warnings-as-errors：

```powershell
cd backend
.\venv\Scripts\python.exe -W error -m pytest -q
```

从仓库根目录运行 compileall：

```powershell
.\backend\venv\Scripts\python.exe -m compileall -q eval backend\app backend\engine scripts\local_smoke.py
```

从仓库根目录重新生成 eval baseline：

```powershell
.\backend\venv\Scripts\python.exe eval\redteam.py --output eval\baseline.json
```

## 通过标准

- local smoke JSON 的 `ok` 必须为 `true`。
- local smoke JSON 的 `contracts.rest_smoke`、`contracts.websocket_event_smoke`、`contracts.fake_provider_path`、`contracts.eval_baseline` 必须全为 `true`。
- 后端 pytest 必须全绿。
- warnings-as-errors pytest 必须全绿。
- compileall 必须 exit 0。
- `eval/baseline.json` 必须可重复生成，runtime 仍为 `fake-local-v0`。

## 命令入口索引

| 领域 | 入口 | 验证 |
| --- | --- | --- |
| smoke | `scripts/local_smoke.py` | `backend/tests/test_local_smoke_script.py` |
| eval runner | `eval/redteam.py` | `backend/tests/test_eval_harness.py` |
| eval judge | `eval/judge.py` | `backend/tests/test_eval_harness.py` |
| provider | `backend/app/services/llm_provider.py` | `backend/tests/test_llm_provider.py` |
| provider 注入 | `backend/app/services/agent_service.py` | `backend/tests/test_agent_service_provider_injection.py` |
| safety policy | `backend/engine/safety/policy.py` | `backend/tests/test_safety_policy.py` |
| safety contract | `backend/app/services/agent_service.py` | `backend/tests/test_agent_service_safety.py`、`backend/tests/test_messages_api_safety_smoke.py` |
| timing | `backend/engine/delivery/timing.py` | `backend/tests/test_delivery_timing.py` |
| REST contract | `backend/app/api/messages.py` | `backend/tests/test_messages_api_smoke.py` |
| WebSocket contract | `backend/app/api/events.py` | `backend/tests/test_websocket_events.py` |

## 发布前人工核对

- 没有新增真实 LLM 调用作为测试依赖。
- 没有要求真实 API key 才能跑 smoke、eval 或 pytest。
- 没有新增前端、dashboard、多角色或朋友圈范围。
- `.project/CURRENT_TASK.md` 已更新为当前 slice。
