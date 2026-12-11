# Mirror World

Mirror World is an AI-driven parallel social world. The current repository is no longer on the early "Week 1 Day 2" product-MVP track; it is focused on a local, testable single-character authenticity kernel for private chat.

The active goal is simple and strict: make one character feel like a real person before expanding to multi-character social systems, Moments, or frontend work.

## Current Status

**Updated:** 2026-07-08

Current implementation focus:

- Single character: Lin Zhixia only.
- Backend runtime: FastAPI, SQLite, REST message API, WebSocket events, waiting window, paced chunk delivery, silence as a first-class action.
- Character kernel: full soul/skill loading from `backend/content/characters/lin_zhixia/`.
- Memory: episodic stream, relevance retrieval, reflections, similar-memory disambiguation, recent visible history guardrails.
- Safety and authenticity: crisis safety branch, visible-output guardrail for customer-service/model/tool tone, prompt-label leak controls.
- Eval and review: fake/local deterministic redteam baseline, negative controls, eval quality gate, dogfood manual review pack and recording flow.
- Provider work: Kimi, MiniMax, fake/local, and runtime OpenAI-compatible provider paths exist; real provider smoke remains manual opt-in only.

Explicitly not included yet:

- No frontend app.
- No multi-character scheduler.
- No Moments/feed.
- No group chat.
- No real LLM judge.
- No production deployment or CI/CD pipeline.

## Quick Start

Run the deterministic local smoke first. It does not need API keys and should stay the default verification path.

```powershell
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
```

For the broader local quality gate:

```powershell
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
```

To run the backend manually:

```powershell
cd backend
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

From the repository root, CLI chat tools are available:

```powershell
.\backend\venv\Scripts\python.exe scripts\cli_chat_v2.py
```

## Optional Provider Configuration

The default deterministic path is `DEFAULT_LLM_PROVIDER=local`.

For Kimi:

```bash
DEFAULT_LLM_PROVIDER=kimi
KIMI_API_KEY=your_kimi_key_here
```

For an OpenAI-compatible provider:

```bash
DEFAULT_LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=your_custom_llm_key_here
LLM_MODEL=your_model_name_here
```

Before starting with a real provider, validate the env file:

```powershell
.\backend\venv\Scripts\python.exe scripts\validate_startup_env.py --env-file backend/.env
```

Real provider smoke is intentionally manual-only. Read `docs/current/Slice3-openai-compatible-provider-manual-smoke-v0.md` before running it.

## Repository Map

```text
wechat/
├── backend/
│   ├── app/                 # FastAPI app, API routes, services, DB models
│   ├── engine/              # Runtime, memory, persona, safety, delivery, scheduler
│   ├── content/characters/  # Canonical runtime character content
│   └── tests/               # Backend and docs contract tests
├── docs/
│   ├── current/             # Active Slice and architecture docs
│   ├── agents/              # Human-readable canonical agent design files
│   ├── guides/              # Testing/deployment/monitoring notes
│   └── archive/             # Older product-phase documents and references
├── eval/                    # Redteam scenarios, baseline, negative controls, manual review templates
├── scripts/                 # Local smoke, quality gates, provider preflight, CLI tools
├── prototype/               # Static prototype references
└── .project/                # Current task tracking
```

## Important Docs

- Current task: [.project/CURRENT_TASK.md](.project/CURRENT_TASK.md)
- Docs index: [docs/README.md](docs/README.md)
- Framework north star: [docs/current/框架愿景与引擎架构.md](docs/current/框架愿景与引擎架构.md)
- Minimum current capability: [docs/current/Slice1-minimum-version.md](docs/current/Slice1-minimum-version.md)
- Dogfood loop: [docs/current/Dogfood-authenticity-loop-v0.md](docs/current/Dogfood-authenticity-loop-v0.md)
- Backend guide: [backend/README.md](backend/README.md)
- Backend quickstart: [backend/QUICKSTART.md](backend/QUICKSTART.md)
- Lin Zhixia runtime content: [backend/content/characters/lin_zhixia/soul.md](backend/content/characters/lin_zhixia/soul.md)
- Lin Zhixia design content: [docs/agents/lin_zhixia/soul.md](docs/agents/lin_zhixia/soul.md)

## Development Principle

Authenticity beats functionality. If a behavior feels like an assistant, a customer service flow, a system placeholder, or a hardcoded performance, it is a product failure until the underlying soul, skill, state, memory, timing, or runtime contract explains it naturally.
