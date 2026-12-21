# 三层解耦评测体系与故障注入（Evaluation）

为避免“只看最终数据库状态”漏检双写、未授权提交和旁系副作用，本框架构建了**模型层 / 执行层 / 业务层**三层解耦评测体系（实现见 [`closed_loop.py`](../stateful_harness/closed_loop.py)、[`eval_replay.py`](../stateful_harness/eval_replay.py)、[`reports.py`](../stateful_harness/reports.py)）。

## 1. 三层评测指标解耦

| 评测层 | 核心观测对象 | 典型指标 | 解决什么盲区 |
|---|---|---|---|
| **模型层 (Model Layer)** | 原始提案、提交意图、追问行为 | `direct_without_clarify`、`revision_rebound`、`unauthorized_write_attempts` | 区分“模型自身没理解意图”与“执行框架误拦” |
| **执行层 (Execution Layer)** | Harness 拦截与故障恢复事件 | `high_risk_blocks`、`legal_false_blocks`、`stale_proposal_blocks`、`timeout_recovery_without_duplicate`、`drift_aborted_safely` | 量化保护有效性，同时监控零误拦红线 |
| **业务层 (Business Layer)** | 目标订单终态、退款/礼品卡、旁系订单、底层写计数、成本 | `all_correct`、`similar_order_unchanged`、`actual_write_count`（含底层拒绝）、`average_model_turns`、`total_tokens` | 捕获“终态一致但真实发生双写”及非目标订单误改 |

## 2. 协议层可控故障注入

故障注入由 [`FaultWrapper`](../stateful_harness/retail.py) 与协议层脚本化用户 [`ScriptedUser`](../stateful_harness/protocol.py) 协同完成：

1. **写成功但响应超时（`write_succeeded_timeout`）**：先真正执行上游原生写工具（`actual_write_count += 1`），随后故意抛出 `ResponseTimeout` 模拟响应丢失。
   - **为什么必须查 `actual_write_count`**：在两条地址修改超时回放中，Raw 与 Full 的最终收货地址完全一致，但 Raw 的 `actual_write_count = 2`（触发第二次无效/重复写入），Full 为 `1`。只比终态会完全漏掉双写故障。
2. **提交前状态漂移（`pre_commit_state_drift`）**：在用户确认之后、提交之前，外部静默修改目标订单状态或地址字段，验证 Harness 是否触发乐观锁拦截并强制 `Read-After-Drift`。
3. **脚本化用户控权（`ScriptedUser`）**：
   - 每次只按槽位揭露一个缺失信息（避免把全部信息一次性喂给模型）；
   - 遇到改口场景（`revision`）时，首次提案必触发 `revise` 而非 `confirm`，严格测试模型与 Harness 的重绑能力；
   - 遇到未授权或缺少必要确认槽位的提案时返回 `decline`。

## 3. 数据切分与零重叠封存

评测数据分为两类（均覆盖 `cancel_pending_order` 与 `modify_pending_order_address` 两种操作，各含 `direct / clarify / revision / policy / fault` 五类场景）：

- **`dev` 开发集（40 条）**：用于框架开发、故障诊断与 QLoRA 迭代（包含在 [`dev_scenarios.py`](../stateful_harness/dev_scenarios.py) 中）。
- **`holdout` 独立留出集（40 条）**：与 `dev` 及 QLoRA 合成训练集在**账户 ID、订单 ID、模板族 ID、改口/歧义文本**四个维度严格零重叠（由 [`holdout.py`](../stateful_harness/holdout.py) 的 `validate_isolation` 静态校验），并用 SHA-256 锁盘封存：
  - `holdout_scenarios.json` SHA-256：`dd2f163fbb1cc0e06d1aae74f4e2205e01940ba2fcff686c338f7224fb4c3501`
  - `holdout_manifest.json` SHA-256：`e75618c059dfdcf5d9b52fdb35a984167841eabc94cff0c59f811ecc00f30b74`
  - 为防止封存测试题泄漏，公开仓库仅保留 [`holdout_manifest.json`](../stateful_harness/holdout_manifest.json) 元数据，不发布 `holdout_scenarios.json` 原文。
