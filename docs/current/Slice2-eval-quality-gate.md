# Slice 2 Eval Quality Gate v0

**更新：** 2026-06-21  
**用途：** 把当前 eval baseline、negative controls 和边界检查收敛成一条可复制的本地质量门禁。

## 命令

```powershell
.\backend\venv\Scripts\python.exe scripts/eval_quality_gate.py --json
```

快速开发时可跳过 local smoke 子进程，只检查脚本核心逻辑：

```powershell
.\backend\venv\Scripts\python.exe scripts/eval_quality_gate.py --json --skip-local-smoke
```

默认命令会运行 existing local smoke，并继续检查 eval harness repeatability、baseline boundary 和 negative controls。

## 覆盖范围

- `local_smoke`：运行 `scripts/local_smoke.py --json`，确认 REST/WebSocket/provider contract 与 baseline 生成仍可通过。
- `eval_harness`：调用 `build_baseline()` 两次，确认 deterministic repeatability，并确认生成结果与 `eval/baseline.json` 一致。
- `baseline_boundary`：确认 baseline 仍为 12 个正式场景，且 negative controls 不进入 baseline。
- `negative_controls`：读取 `eval/negative_controls.json`，用现有 `judge_scenario` 验证负例降分或 `manual_review_required` 标记。

## 输出字段

JSON summary 包含：

- `gate_id`：固定为 `slice2-eval-quality-gate-v0`。
- `ok`：所有未跳过步骤都通过时为 `true`。
- `contracts`：按步骤名汇总 `true` / `false` / `skipped`。
- `steps`：每个步骤的详细结果，包括 `baseline_boundary`、`negative_controls`、命令返回码和失败明细。

## 失败处理顺序

1. `local_smoke` 失败：先看输出中的子步骤，确认是 REST/WebSocket/provider contract 还是 baseline 生成失败。
2. `eval_harness` 失败：先检查 `eval/scenarios/`、`eval/redteam.py`、`eval/baseline.json` 是否不一致。
3. `baseline_boundary` 失败：确认是否误把 `negative_*` 场景放进了 `eval/scenarios/` 或 baseline。
4. `negative_controls` 失败：检查 fixture 的 `expected_failed_dimensions` 是否仍符合当前 `judge.py` 规则。

## 边界

这个 gate 不是真实产品评审，也不替代人工复核。它只验证 deterministic fake/local eval 资产、规则化 judge 和文档化负例的本地一致性。它不接真实 LLM，不修改运行时行为，不覆盖前端或多角色体验。
