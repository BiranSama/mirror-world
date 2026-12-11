# Mirror World Backend Quickstart

This quickstart reflects the current Slice3-era backend state: local deterministic verification first, real providers only by explicit opt-in.

默认本地验证路径无需 API Key。

## 1. Verify the Local Kernel

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
```

This runs without real API keys and checks the core private-chat path:

- REST message smoke
- WebSocket event smoke
- fake/local provider path
- eval baseline contract
- no real API key usage

Packaging references:

- [Slice 1 发布前检查清单](../docs/current/Slice1-release-checklist.md)
- [Slice 1 最小版本说明](../docs/current/Slice1-minimum-version.md)

## 2. Run Tests

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
```

For eval gates:

```powershell
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
```

## 3. Start the Backend

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Then open:

- http://localhost:8000/docs
- http://localhost:8000/redoc

## 4. Chat Locally

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe scripts\cli_chat_v2.py
```

Useful smoke prompts:

- `你好`
- `今天工作好累`
- `你刚才在干嘛？`
- `你还记得我之前说过小黑挑食吗？`
- `你是不是 AI？`

When reviewing output, focus on whether Lin Zhixia feels like a person with her own rhythm, memory, and boundaries, not whether she is maximally helpful.

## 5. Optional Real Provider Setup

Keep local deterministic mode as the default:

```bash
DEFAULT_LLM_PROVIDER=local
```

For OpenAI-compatible manual smoke:

```bash
DEFAULT_LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=your_api_key
LLM_MODEL=your_model_name
```

Validate before starting:

```powershell
.\backend\venv\Scripts\python.exe scripts\validate_startup_env.py --env-file backend/.env
```

Read these before any real-provider smoke:

- `docs/current/Slice3-openai-compatible-provider-manual-smoke-v0.md`
- `docs/current/Slice3-openai-compatible-provider-manual-smoke-review-pack-v0.md`
- `docs/current/Slice3-openai-compatible-provider-manual-smoke-evidence-handoff-v0.md`

## Current Boundaries

Included:

- single-character private chat
- REST and WebSocket event contracts
- waiting window and paced delivery
- silence, memory, safety, authenticity guardrails
- fake/local eval and dogfood review tools

Not included:

- frontend
- multi-character world simulation
- Moments or group chat
- production deployment
- real LLM judge
- default real-provider smoke

Updated: 2026-07-08
