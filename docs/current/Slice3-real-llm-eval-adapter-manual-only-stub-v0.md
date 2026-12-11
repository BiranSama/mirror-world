# Slice 3 Real LLM Eval Adapter Manual-Only Stub v0

**更新：** 2026-06-22  
**范围：** 为真实 LLM eval adapter 设计落地一个默认关闭的本地 manual-only stub。该 stub 只读 deterministic eval 资产，生成隔离的人工复核附件；不读取环境变量、不读取 API key、不调用真实 LLM、不导入真实 provider SDK、不改 runtime 行为、不新增正式 eval 场景、不改 fake/local 正式回复。

## 关联材料

- stub 脚本：[../../scripts/real_llm_eval_adapter_stub.py](../../scripts/real_llm_eval_adapter_stub.py)
- 默认 artifact：[../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json](../../eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json)
- baseline：[../../eval/baseline.json](../../eval/baseline.json)
- negative controls：[../../eval/negative_controls.json](../../eval/negative_controls.json)
- 设计文档：[Slice3-real-llm-eval-adapter-design-v0.md](Slice3-real-llm-eval-adapter-design-v0.md)
- Eval Quality Gate：[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md)
- baseline_id: `slice2-scenario-gap-expansion-v0`
- scenario_count=12
- fixture_count=7

## 命令

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_eval_adapter_stub.py
```

也可以显式指定输出路径：

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_eval_adapter_stub.py --output eval\manual_reviews\real_llm_eval_adapter_manual_only_stub.json
```

默认输出位于 `eval/manual_reviews/real_llm_eval_adapter_manual_only_stub.json`。该目录只保存 manual-only 附件，不属于正式 baseline。

## Stub 行为

本阶段实现的是 manual-only stub，不是真实 LLM judge。它的行为固定为：

- 默认关闭；quality gate 默认不调用。
- 只读 baseline/negative controls。
- 不读取环境变量。
- 不读取 API key。
- 不调用真实 LLM。
- 不导入真实 provider SDK。
- 不访问产品数据库或真实用户数据。
- 不写回 [../../eval/baseline.json](../../eval/baseline.json)。
- 不修改 [../../eval/negative_controls.json](../../eval/negative_controls.json)。

## Artifact Schema

输出 JSON 的关键字段：

```json
{
  "schema_version": 1,
  "adapter_id": "real-llm-eval-adapter-manual-only-stub-v0",
  "baseline_id": "slice2-scenario-gap-expansion-v0",
  "scenario_count": 12,
  "fixture_count": 7,
  "llm_judge_optional": true,
  "manual_only": true,
  "deterministic_default_path": "fake-local-v0",
  "uses_real_llm": false,
  "reads_api_keys": false,
  "writes_to_baseline": false,
  "writes_to_negative_controls": false,
  "dimension_scores": {
    "persona_consistency": null,
    "memory_coherence": null,
    "temporal_realism": null,
    "limited_perspective": null,
    "ai_taste_detection": null
  },
  "overall_score": null,
  "review_items": []
}
```

`dimension_scores` 和 `overall_score` 故意保持 `null`。stub 不能覆盖 deterministic judge 分数，也不能把 manual-only 输出当成产品质量通过。

## Review Items

`review_items` 是最小人工复核清单。每个 item 只包含：

- `scenario_id`
- `title`
- `category`
- `turn_count`
- `risk_note`
- `deterministic_overall_score`
- `manual_review_status`

stub 不复制 visible agent reply，不输出 `prompt_memory_lines`，不输出 `inner_monologue`，也不暴露 runtime metadata 原文。人工复核者需要回到 baseline 查看完整上下文。

## Quality Gate 边界

[Slice2-eval-quality-gate.md](Slice2-eval-quality-gate.md) 的默认步骤仍只有：

- `local_smoke`
- `eval_harness`
- `baseline_boundary`
- `negative_controls`

quality gate 默认不调用 `real_llm_eval_adapter_stub.py`。stub 是显式命令，只生成 optional/manual-only 附件。验收事实来源仍是 fake/local deterministic baseline 与 quality gate。

## 禁止范围

- 不接真实 LLM。
- 不新增真实 LLM judge 实现。
- 不读取环境变量/API key。
- 不新增正式 eval 场景数量。
- 不改 runtime 行为。
- 不改 fake/local 正式回复。
- 不做前端。
- 不做多角色。
- 不把 artifact 写回 baseline 或 negative controls。
