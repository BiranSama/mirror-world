# Backend Feature Surface

Updated: 2026-07-08

This file summarizes what the backend currently does. It replaces the older Week 1 feature list.

## Runtime and Transport

- FastAPI application in `backend/app/main.py`.
- REST message API in `backend/app/api/messages.py`.
- WebSocket event stream in `backend/app/api/events.py`.
- Waiting-window merge in `backend/app/services/message_queue.py`.
- Paced chunk delivery in `backend/app/services/message_delivery.py` and `backend/engine/delivery/timing.py`.
- Runtime loop and action execution in `backend/engine/runtime/`.
- Built-in actions in `backend/engine/actions/`, including `send_message` and `stay_silent`.

## Character and Prompting

- Runtime character content loads from `backend/content/characters/lin_zhixia/`.
- Persona loading is handled by `backend/engine/persona/loader.py`.
- Legacy app-service adapter is in `backend/app/utils/soul_parser.py`.
- Prompt assembly includes full soul content, chat/proactive skills, character state, memories, and pending silence/recovery context.
- Generic assistant fallback is forbidden.

## Memory and Perspective

- Episodic memory stream in `backend/engine/memory/stream.py`.
- Relevant memory retrieval with recency/importance/relevance scoring.
- Reflection and forgetting support.
- Similar-memory disambiguation and prompt memory labeling.
- Recent visible-history retrieval guardrails.
- Cognitive map scaffolding in `backend/engine/perspective/`.

## Authenticity and Safety

- Visible private-chat guardrail in `backend/engine/authenticity/visible_guardrail.py`.
- Guardrail blocks high-confidence customer-service/model/tool-like visible replies into silence.
- Silence recovery and pending-item handling in `backend/engine/suspense/`.
- Safety policy hook in `backend/engine/safety/policy.py`.
- Safety branch avoids writing crisis template responses into persona memory.

## Provider Layer

- Provider abstraction in `backend/app/services/llm_provider.py`.
- Supported paths:
  - fake/local deterministic provider
  - Kimi
  - MiniMax
  - custom OpenAI-compatible chat completions provider
- Startup env validation in `scripts/validate_startup_env.py`.
- Real provider smoke remains manual-only and outside default eval.

## Eval, Smoke, and Dogfood Tools

- Local smoke: `scripts/local_smoke.py`
- Eval quality gate: `scripts/eval_quality_gate.py`
- Redteam harness: `eval/redteam.py`
- Rule-based judge: `eval/judge.py`
- Baseline scenarios: `eval/scenarios/`
- Negative controls: `eval/negative_controls.json`
- Dogfood record tool: `scripts/dogfood_record.py`
- Dogfood review pack: `scripts/dogfood_review_pack.py`
- Real-provider boundary/readiness gates:
  - `scripts/real_llm_provider_boundary_source_gate.py`
  - `scripts/pre_real_llm_readiness_gate.py`

## Current API Shape

### `POST /api/messages`

Example request:

```json
{
  "user_id": "test_user",
  "agent_id": "lin_zhixia",
  "content": "今天工作好累",
  "conversation_id": "1",
  "enable_waiting_window": true,
  "enable_split_delivery": true
}
```

Responses may represent:

- visible character messages
- chunked delivery plans
- `stay_silent` / `read_no_reply`
- safety responses

The public response must not expose inner monologue, prompt labels, guardrail match terms, API keys, or internal diagnostics.

## Current Non-Goals

- No frontend.
- No multi-character world scheduler.
- No Moments/feed.
- No group chat.
- No production deployment.
- No real LLM judge.
- No automatic real-provider smoke.

## Verification Commands

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
.\backend\venv\Scripts\python.exe scripts\real_llm_provider_boundary_source_gate.py --json
.\backend\venv\Scripts\python.exe scripts\pre_real_llm_readiness_gate.py --json
```
