# Slice 3 Runtime Custom OpenAI-Compatible Provider v0

**更新：** 2026-06-23  
**范围：** 记录当前 runtime 已新增的 `openai_compatible` provider。该 provider 是显式运行时配置路径，和此前 manual-only preflight/stub/readiness gate 是不同边界。

## 关联材料

- runtime provider：[../../backend/app/services/llm_provider.py](../../backend/app/services/llm_provider.py)
- settings：[../../backend/app/config.py](../../backend/app/config.py)
- startup env validator：[../../scripts/validate_startup_env.py](../../scripts/validate_startup_env.py)
- backend env 示例：[../../backend/.env.example](../../backend/.env.example)
- backend README：[../../backend/README.md](../../backend/README.md)
- provider 测试：[../../backend/tests/test_llm_provider.py](../../backend/tests/test_llm_provider.py)
- startup env 测试：[../../backend/tests/test_startup_env_validation.py](../../backend/tests/test_startup_env_validation.py)
- start script 测试：[../../backend/tests/test_start_scripts.py](../../backend/tests/test_start_scripts.py)

## Runtime Provider 配置

`DEFAULT_LLM_PROVIDER=openai_compatible` 会走 `OpenAICompatibleProvider`，并要求以下环境变量都有真实配置：

```bash
DEFAULT_LLM_PROVIDER=openai_compatible
LLM_BASE_URL=https://api.example.com/v1
LLM_API_KEY=your_custom_llm_key_here
LLM_MODEL=your_model_name_here
```

运行前必须把所有 `your_*` 示例占位值替换成真实配置；startup env validator 会拒绝未替换的占位值。

`LLM_BASE_URL` 会移除末尾 `/`，请求固定发往：

```text
{LLM_BASE_URL}/chat/completions
```

请求使用 OpenAI-compatible chat completions 形状：

- `Authorization: Bearer <LLM_API_KEY>`
- `model`
- `messages`
- `max_tokens`
- `temperature`

## Startup Env 边界

启动脚本统一调用：

```bash
python scripts/validate_startup_env.py --env-file backend/.env
```

validator 会根据 `DEFAULT_LLM_PROVIDER` 检查必需字段：

| provider | required keys |
| --- | --- |
| `local` / `fake` | none |
| `kimi` | `KIMI_API_KEY` |
| `minimax` | `MINIMAX_API_KEY`, `MINIMAX_GROUP_ID` |
| `anthropic` | `ANTHROPIC_API_KEY` |
| `openai_compatible` | `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` |

空值和 `your_*` 示例占位值会被拒绝。`local`/`fake` 仍是无真实 key 的本地 deterministic 路径。

## 与 Slice3 Manual-Only Gate 的关系

此前的 `real_llm_provider_boundary_source_gate.py`、`real_llm_provider_preflight.py`、`real_llm_provider_branch_stub.py` 和 artifact writer 仍然只约束 manual-only preflight/stub 路径：

- 不进入 `eval_quality_gate` 默认路径。
- 不写 `eval/baseline.json` 或 negative controls。
- 不作为真实 provider 质量证明。
- `uses_real_llm=false` 只描述这些被扫描的 preflight/stub 文件，不代表全仓库 runtime 没有真实 provider。

新的 runtime provider 由 `DEFAULT_LLM_PROVIDER=openai_compatible` 显式启用，并由 startup env validator 与 provider 单测守住配置和请求契约。

## 当前验收边界

- `Noop/local/fake` 路径不需要真实 key。
- `openai_compatible` 缺任一 `LLM_*` 配置时启动前失败。
- provider 单测用 `httpx.MockTransport` 验证请求结构，不调用真实网络。
- eval baseline、readiness gate、manual review artifact 仍保持和 runtime provider 分离。

## 下一步候选

下一阶段可以做 provider manual smoke 文档，定义如何在人工确认的情况下用真实 OpenAI-compatible endpoint 做一次显式 smoke，并把结果写入 manual review artifact；也可以把 Kimi/MiniMax 迁移成 `openai_compatible` alias 配置，减少 provider 分支数量。
