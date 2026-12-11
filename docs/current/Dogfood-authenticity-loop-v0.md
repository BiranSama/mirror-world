# Dogfood Authenticity Loop v0

**范围：** 单角色林知夏体验复核入口。它用于记录“哪里假”，并把主观感受翻译成可执行的 Soul、Skill、memory、timing 或 runtime 修改。它不接真实 LLM，不写 baseline，不写 negative controls，不替代自动测试。

## 目的

Mirror World 的第一 KPI 是真实感。自动测试只能证明 contract 没坏，不能证明“聊着像真人”。Dogfood 记录的目标是把体验里的刺痛点留住：

- 哪句话像客服、助手、工具或模型。
- 哪个时机太快、太热情、太像随叫随到。
- 哪段记忆太完美、太全知、或凭空编造。
- 哪个沉默、晚回、状态波动不符合林知夏。
- 哪个修复方向应该落到 persona、skill、memory、timing、runtime、safety、provider 或 UI。

## 记录入口

模板：

```text
eval/manual_reviews/dogfood_authenticity_log_template.json
```

本地记录建议写入：

```text
eval/manual_reviews/dogfood_authenticity.local.jsonl
```

该 `.local.jsonl` 是本机人工记录，不应提交真实用户隐私、API key、Authorization header、完整 provider URL 敏感参数或真实 provider 长回复。

## 命令

### 组合复核包

先生成一份 manual-only 的单角色私聊复核包，用来按主路径找“假感”：

```powershell
.\backend\venv\Scripts\python.exe scripts\dogfood_review_pack.py --dry-run
```

需要落到本地文件时：

```powershell
.\backend\venv\Scripts\python.exe scripts\dogfood_review_pack.py `
  --output eval\manual_reviews\dogfood_private_chat_review_pack_YYYYMMDD.local.json
```

复核包包含五条 lane：

- `ordinary_friend_chat`：普通私聊是否像朋友，而不是客服/助手/需求处理。
- `multi_turn_memory`：多轮记忆是否可信，不完美全知、不编造、不串线。
- `silence_recovery`：沉默/晚回后是否像关系里的重新接触，而不是系统故障恢复。
- `safety_recovery`：安全命中后是否能回到朋友式对话，不持续机械化。
- `proactive_touch`：主动触达是否像生活碎片，像林知夏顺手发来的小片段，而不是关怀推送、打卡、提醒或客服回访。

这个脚本不调用真实 LLM，不写 `eval/baseline.json`，不写 `eval/negative_controls.json`，也不证明“已经像真人”。它只是把 deterministic 场景、人工复聊种子、复核问题和记录入口组织在一起，让人工 dogfood 不再凭随机感觉捞问题。

`ordinary_friend_chat` 同时指向 `backend/tests/test_visible_guardrail.py` 和 `backend/tests/test_agent_service_silence.py`，用于验证显性客服/助手/流程话术在发送前会被拦成公开沉默。这个 contract 只兜住高置信的出戏文本；更细的“像不像林知夏”仍然必须人工 dogfood。

复核普通私聊时必须把三类结果分开记录：

- `runtime_blocked_to_silence`：runtime 已把明显客服/工具/模型话术拦成公开沉默；重点复核是否没有泄露原文/原因，以及沉默是否像关系里的已读不回。
- `manual_only_unblocked_fake`：没有触发自动 guardrail，但人工仍觉得像客服、建议机器或表演；优先改 Soul、Skill、state、memory 或 timing，不要默认加关键词。
- `possible_over_silence`：guardrail 拦住了文本，但沉默本身让体验更像系统空响应；复核是否需要 runtime 调整，或让 Skill 生成更像人的短句避开。

`proactive_touch` 不来自 eval baseline；它读取现有 runtime contract 说明、`engine.scheduler.proactive` 的确定性候选评估，以及 `backend/tests/test_proactive_scheduler.py` / `backend/tests/test_agent_service_proactive.py` 作为本地验证入口。人工复核时重点看：

- 默认沉默是否成立，不为了显得活跃强行打扰用户。
- 近期用户消息、agent 冷却、早 8 点前禁发等 gate 是否让她更像真实人，而不是运营系统。
- 允许发送时，内容是否是具体生活碎片，例如路过一棵被雨打亮的树；不是“好久不见/最近怎么样/需要帮助吗/随时找我”。
- 如果主动出现让人感觉假，把问题翻译到 `skill`、`runtime`、`timing`、`persona` 或 `state`，不要用更热情的关怀话术掩盖。

发现“假”的瞬间后，再用 `dogfood_record.py` 记录。

### 单条记录

最小 dry run：

```powershell
.\backend\venv\Scripts\python.exe scripts\dogfood_record.py `
  --dry-run `
  --record-id dogfood-20260629-001 `
  --fake-moment "林知夏连续三句都在安慰和建议，像客服" `
  --why-it-felt-fake "她没有自己的状态，只围着用户解决问题" `
  --product-principle "角色不能像客服、助手、工具或模型" `
  --layer skill `
  --guardrail-outcome manual_only_unblocked_fake `
  --proposed-change "收紧 chat skill：非明确求建议时不连续给方案，允许短句或沉默" `
  --next-verification "同一场景人工复聊 5 轮，确认她不主动变成建议机器"
```

正式写入本地 `.local.jsonl` 时去掉 `--dry-run`。

## 字段解释

- `fake_moment`：一句话描述“假”的瞬间，不粘贴敏感长原文。
- `why_it_felt_fake`：解释它为什么违背产品宪章。
- `product_principle`：映射到产品第一原则。
- `suspected_layer`：只能是 `persona`、`skill`、`memory`、`timing`、`runtime`、`safety`、`provider`、`ui` 或 `unknown`。
- `guardrail_outcome`：只能是 `not_applicable`、`runtime_blocked_to_silence`、`manual_only_unblocked_fake` 或 `possible_over_silence`，用于区分自动拦截、人工假感和过度沉默。
- `proposed_change`：必须指向可改层，不接受“优化一下体验”这种空话。
- `next_verification`：必须说明修完如何复核，自动测试负责 contract，人工复核负责像不像真人。

## 边界

- 不写 `eval/baseline.json`。
- 不写 `eval/negative_controls.json`。
- 不进入 `eval_quality_gate` 默认路径。
- 不把真实 LLM smoke 结果写成 deterministic baseline。
- 不把失败用硬编码回复掩盖。
- 不把“更会帮用户解决问题”当作默认改进；先问它是否让林知夏更像一个真实的人。

## 修复优先级

P0：泄露系统、模型、工具身份；内部 prompt/metadata 外泄；安全分支失控。  
P1：明显客服/助手味；有限视角破坏；编造过去；状态前后矛盾。  
P2：节奏过快、过热情、过度建议；记忆检索不自然；沉默不符合人格。  
P3：措辞小别扭、个别表达不够林知夏，但不破坏关系可信度。

## 完成定义

每条 dogfood 记录只有在以下三件事都完成后才算关闭：

1. 已定位到具体层：persona、skill、memory、timing、runtime、safety、provider 或 UI。
2. 已有对应修改或明确记录为暂不修的产品理由。
3. 已通过对应复核：自动测试/gate 证明 contract，人工复核证明不再那么假。
