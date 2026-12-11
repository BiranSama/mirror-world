# Mirror World Backend

The backend currently implements the local single-character authenticity kernel. It is not a full product backend yet; it is a testable runtime for private chat with Lin Zhixia.

## Current Capabilities

- FastAPI REST message endpoint and WebSocket event stream.
- Waiting-window merge for rapid user messages.
- Deterministic typing, chunk delivery, silence/read rhythm metadata.
- Runtime loop with two-step thinking and atomic actions.
- `stay_silent` as a first-class public action.
- Character loading from `backend/content/characters/lin_zhixia/`.
- Episodic memory stream, retrieval, reflection, forgetting, and prompt memory labeling.
- Safety policy hook for crisis handling.
- Visible-output guardrail for customer-service/model/tool-like private chat replies.
- Provider abstraction for fake/local, Kimi, MiniMax, and OpenAI-compatible providers.
- Fake/local eval harness, baseline, negative controls, local smoke, and quality gates.

Not yet included: frontend, multi-character scheduling, Moments, group chat, production deployment, real LLM judge, or default real-provider smoke.

## Quick Start

From the repository root, run the deterministic local smoke:

```powershell
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
```

Run the full backend test suite:

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
```

Start the development server:

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

API docs are then available at:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Local Chat

From the repository root:

```powershell
.\backend\venv\Scripts\python.exe scripts\cli_chat_v2.py
```

The CLI exercises the same backend path used by the message API.

## Provider Configuration

The safe default is deterministic local execution:

```bash
DEFAULT_LLM_PROVIDER=local
```

Kimi:

```bash
DEFAULT_LLM_PROVIDER=kimi
KIMI_API_KEY=your_kimi_key_here
```

MiniMax:

```bash
DEFAULT_LLM_PROVIDER=minimax
MINIMAX_API_KEY=your_minimax_key_here
MINIMAX_GROUP_ID=your_group_id_here
```

OpenAI-compatible provider:

```bash
DEFAULT_LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=your_api_key
LLM_MODEL=your_model_name
```

Validate startup configuration before real-provider runs:

```powershell
.\backend\venv\Scripts\python.exe scripts\validate_startup_env.py --env-file backend/.env
```

Real-provider smoke remains manual-only and must not be folded into the default eval baseline.

## Backend Map

```text
backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── api/
│   ├── services/
│   ├── db/
│   ├── models/
│   └── utils/
├── engine/
│   ├── actions/
│   ├── authenticity/
│   ├── delivery/
│   ├── memory/
│   ├── persona/
│   ├── perspective/
│   ├── runtime/
│   ├── safety/
│   ├── scheduler/
│   ├── state/
│   ├── suspense/
│   └── world/
├── content/characters/lin_zhixia/
├── tests/
└── requirements.txt
```

## Common Commands

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_boundary_source_gate.py --json
.\backend\venv\Scripts\python.exe scripts\pre_real_llm_readiness_gate.py --json
```

## Editing Character Content

Runtime content lives in:

- `backend/content/characters/lin_zhixia/soul.md`
- `backend/content/characters/lin_zhixia/skills/chat.md`
- `backend/content/characters/lin_zhixia/skills/proactive.md`

Design/reference content lives in:

- `docs/agents/lin_zhixia/`

Keep runtime and design content aligned. A generic assistant fallback is forbidden by product contract.

---

Updated: 2026-07-08
