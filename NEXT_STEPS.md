# Next Steps

## Current Position

Updated: 2026-07-08

The project is past the early Week 1 scaffold. The active line is the single-character private-chat authenticity kernel, with local fake/deterministic verification and manual-only real-provider opt-in preparation.

Recently established:

- Lin Zhixia is the only active runtime character.
- REST/WebSocket message contracts exist.
- Waiting window, paced delivery, silence, safety, memory, and visible-output guardrails are implemented.
- Eval baseline, negative controls, local smoke, quality gate, source gate, readiness gate, and dogfood review tooling exist.
- Real provider paths exist, but real smoke has not been run by default and must remain explicit/manual.

## Immediate Engineering Priority

1. Run the current gates and keep them green:

```powershell
.\backend\venv\Scripts\python.exe -m pytest -q
.\backend\venv\Scripts\python.exe scripts\local_smoke.py --json
.\backend\venv\Scripts\python.exe scripts\eval_quality_gate.py --json
```

2. Dogfood ordinary private chat and record failures with `guardrail_outcome`:

- `runtime_blocked_to_silence`
- `manual_only_unblocked_fake`
- `possible_over_silence`
- `not_applicable`

3. Improve Lin Zhixia's state/rhythm/memory experience without turning the visible guardrail into a keyword wall.

## Product/Experience Work

Focus on failures that make the character feel fake:

- She is too available or too eager to help.
- She answers like customer support.
- She remembers like a database rather than a friend.
- She uses silence in a way that feels like a system blank.
- She lacks her own life state in ordinary replies.
- She over-explains herself or the system.

Preferred fix order:

1. Soul/skill wording.
2. Character state and rhythm.
3. Memory retrieval and prompt labeling.
4. Runtime contract.
5. Guardrail expansion only for high-confidence visible-output failures.

## Do Not Start Yet

- Frontend implementation.
- Multi-character scheduler.
- Moments/feed.
- Group chat.
- Real LLM judge.
- Production deployment.

These stay out of scope until the single-character private-chat loop feels convincing.

## Key References

- Current task: `.project/CURRENT_TASK.md`
- Dogfood loop: `docs/current/Dogfood-authenticity-loop-v0.md`
- Slice minimum capability: `docs/current/Slice1-minimum-version.md`
- Real provider evidence handoff: `docs/current/Slice3-openai-compatible-provider-manual-smoke-evidence-handoff-v0.md`
- Runtime character content: `backend/content/characters/lin_zhixia/`
- Design character content: `docs/agents/lin_zhixia/`
