# Slice 3 Real LLM Opt-In Dry-Run Adapter Shell v0

**更新：** 2026-06-22  
**范围：** 新增只读 dry-run adapter shell，复用 config guard 的默认关闭/显式 opt-in 校验，只生成结构化 dry-run 状态与未来 artifact schema 草案。不读取 API key、不导入 provider SDK、不调用真实 LLM、不写 baseline/negative controls、不进入 `scripts/eval_quality_gate.py` 默认路径。

## 关联材料

- dry-run shell：[../../scripts/real_llm_opt_in_dry_run_adapter.py](../../scripts/real_llm_opt_in_dry_run_adapter.py)
- config guard：[../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py)
- config guard 文档：[Slice3-real-llm-opt-in-config-guard-v0.md](Slice3-real-llm-opt-in-config-guard-v0.md)
- quality gate：[../../scripts/eval_quality_gate.py](../../scripts/eval_quality_gate.py)

## dry-run shell 目的

dry-run shell 目的不是接入真实 LLM，而是把未来 adapter 的外层执行形状固定下来：

- 默认只输出结构化 dry-run 状态。
- 默认 `uses_real_llm=false`。
- 默认 `reads_api_keys=false`。
- 默认不导入 provider SDK。
- 默认不调用真实 LLM。
- 默认不写 `eval/baseline.json` 或 `eval/negative_controls.json`。
- 默认不进入 `scripts/eval_quality_gate.py` 的默认路径。

## config guard 复用方式

dry-run shell 调用 [../../scripts/real_llm_opt_in_config.py](../../scripts/real_llm_opt_in_config.py) 的 `build_config_status()`：

- 默认关闭时，config guard 返回 `ok=true`、`enabled=false`。
- 显式 opt-in 缺 provider/model 时，config guard 返回 deterministic 失败。
- dry-run shell 原样把 `config_status` 放入输出，不尝试补全 provider、model 或 API key。

示例：

```powershell
.\backend\venv\Scripts\python.exe scripts\real_llm_opt_in_dry_run_adapter.py --json
.\backend\venv\Scripts\python.exe scripts\real_llm_opt_in_dry_run_adapter.py --json --enable-real-llm
```

第二条命令会失败并输出 `missing_provider`、`missing_model`，但仍然不读取 API key、不导入 provider SDK、不调用真实 LLM。

## artifact schema 草案

当前输出包含未来 artifact schema 草案：

```json
{
  "schema_version": 1,
  "artifact_id": "real-llm-opt-in-dry-run-artifact-v0",
  "manual_only": true,
  "llm_judge_optional": true,
  "uses_real_llm": false,
  "reads_api_keys": false,
  "overall_score": null,
  "dimension_scores": {
    "persona_consistency": null,
    "memory_coherence": null,
    "temporal_realism": null,
    "limited_perspective": null,
    "ai_taste_detection": null
  },
  "review_items": []
}
```

该 schema 只是草案，不写入文件，不替代 manual-only stub，不进入 baseline，不进入 negative controls。

## 默认关闭和无 key/provider 边界

无 key/provider 边界固定为：

- 不读取 API key。
- 不读取环境变量中的 provider key。
- 不导入 provider SDK。
- 不调用真实 LLM。
- 不写 baseline/negative controls。
- 不改 runtime。
- 不新增正式 eval 场景。
- 不做前端。
- 不做多角色。

如果后续阶段要真正读取 key 或导入 provider SDK，必须作为新的显式 opt-in 目标单独实现，并继续证明默认 fake/local 路径不变。
