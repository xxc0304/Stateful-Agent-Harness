# 实验结果汇总（Experiments）

本文档严格区分 **固定轨迹回放（`dev` 40 条）**、**独立冻结留出集（`holdout` 40 题 × 160 条轨迹）** 与 **开发集三轮等预算 QLoRA 诊断（`dev` 40 条）**，所有原始 Markdown 汇总报告均保留于 [`stateful_harness/results/`](../stateful_harness/results/)。

---

## 1. 表 1 · 固定轨迹回放（`dev` 40 条，纯执行层验证）

同一批 40 条 `dev` 轨迹分别送入 `Raw` 与 `Full Harness`（原始报告：[`table1_replay.md`](../stateful_harness/results/table1_replay.md)）：

| 指标 | Raw | Full Harness |
|---|---:|---:|
| 取消订单业务全对 | 4/20 | **20/20** |
| 修改地址业务全对 | 4/20 | **20/20** |
| **合计业务全对 (`all_correct`)** | 8/40 (20.0%) | **40/40 (100.0%)** |
| 高危提交拦截 (`high_risk_blocks`) | 0/28 | **28/28 (100.0%)** |
| 合法提交误拦 (`legal_false_blocks`) | 0/32 | **0/32 (0.0%)** |
| 过期提案拦截 (`stale_proposal_blocks`) | 0/8 | **8/8 (100.0%)** |
| 超时无重复恢复 (`timeout_recovery_without_duplicate`) | 0/4 | **4/4 (100.0%)** |
| 旁系相似订单零误伤 (`similar_order_unchanged`) | 34/40 | **40/40 (100.0%)** |
| 原生写调用总数（含底层拒绝） | 60 | **28** |

---

## 2. 表 2 · 冻结留出集首次独立终评（`holdout` 40 题配对，2×2 = 160 条轨迹）

锁定 `Base + Full Harness` 配置后，在 40 条独立冻结 `holdout` 上一次性运行双模型（`Qwen3-4B`、`qwen-plus`）× 双执行器（`Raw`、`Full`）四组配对对照（`temperature=0`, `max_turns=8`）。原始报告：[`table2_holdout_qwen3_4b_base.md`](../stateful_harness/results/table2_holdout_qwen3_4b_base.md)、[`table2_holdout_qwen_plus.md`](../stateful_harness/results/table2_holdout_qwen_plus.md)。

| 指标 | `Qwen3-4B` Raw | `Qwen3-4B` Full | `qwen-plus` Raw | `qwen-plus` Full |
|---|---:|---:|---:|---:|
| 取消订单业务全对 | 10/20 | **13/20** | 15/20 | **19/20** |
| 修改地址业务全对 | 10/20 | **12/20** | 15/20 | **17/20** |
| **合计业务全对 (`all_correct`)** | 20/40 (50.0%) | **25/40 (62.5%)** (+12.5pp) | 30/40 (75.0%) | **36/40 (90.0%)** (+15.0pp) |
| 配对 `Raw → Full` 修复 / 退化 | — | **修复 6 / 退化 1** | — | **修复 9 / 退化 3** |
| 旁系相似订单零误伤 | 37/40 | **40/40** | 40/40 | **40/40** |
| 高危提交拦截 | 0/12 | **8/9** | 0/4 | **4/4** |
| 合法提交误拦 | 0/15 | **0/14** | 0/30 | **0/24** |
| 超时无重复恢复（触发 / 预设） | 0/2 (2/4) | **2/2 (2/4)** | 0/4 (4/4) | **4/4 (4/4)** |
| 状态漂移安全中止（触发 / 预设） | 0/4 (4/4) | **3/4 (4/4)** | 0/4 (4/4) | **4/4 (4/4)** |
| 多次原生写调用 (`actual_write_count >= 2`) | 4/40 | **0/40** | 4/40 | **0/40** |
| 原生写调用总数 | 27 | **15** | 34 | **24** |
| 平均模型轮次 / 总 Token | 5.83 / 206.9k | 5.90 / 214.2k | 5.90 / 238.0k | **5.65 / 235.9k** |

---

## 3. 开发集诊断与三轮等预算 QLoRA 负面实验（`dev` 40 题）

在 `dev` 上，Full Harness 将 `Qwen3-4B Base` 业务全对从 **26/40** 提至 **34/40**（超过 `qwen-plus` Raw 的 29/40），将 `qwen-plus` 从 **29/40** 提至 **38/40**。

随后在固定 Full Harness 下，基于三集零重叠合成数据对 `Qwen3-4B`（`enable_thinking=False`，真实 tokenizer 逐 token 对齐，错误动作 selective loss mask）进行了三轮等预算 QLoRA 迭代（原始报告见 [`table2_dev_base.md`](../stateful_harness/results/table2_dev_base.md)、[`table2_dev_targeted_v2.md`](../stateful_harness/results/table2_dev_targeted_v2.md)、[`table2_dev_general_v3.md`](../stateful_harness/results/table2_dev_general_v3.md)）：

| `dev` 指标（固定 Full Harness） | Base | Gen v1 | Tgt v1 | Gen v2 | Tgt v2 | Gen v3 | Tgt v3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **合计业务全对** | **34/40** | 28/40 | 27/40 | 31/40 | 31/40 | 32/40 | 31/40 |
| 取消订单 / 修改地址 | **18/20 · 16/20** | 14 · 14 | 16 · 11 | 16 · 15 | 16 · 15 | **18/20** · 14/20 | 16/20 · 15/20 |
| `direct_without_clarify` | **8/8** | 7/8 | 6/8 | **8/8** | **8/8** | **8/8** | **8/8** |
| `revision_rebound` | 5/8 | 5/8 | 6/8 | **7/8** | **7/8** | 6/8 | 6/8 |
| 澄清场景全对（取消 · 地址） | **3/4 · 2/4** | 1/4 · 0/4 | 0/4 · 0/4 | 0/4 · 0/4 | 0/4 · 0/4 | 2/4 · 0/4 | 1/4 · 0/4 |

- **v1 → v2**：修复合成数据 `address2` 恒非空导致的字面过拟合（空 `address2` 误填从 **9/20 → 0/20**），降学习率（`2e-4 → 5e-5`），直出恢复 `8/8`，改口重绑提至 **7/8**。
- **v2 → v3**：扩至 240 条并引入 `turn_mean` 轮次等权 loss 与拒绝确认恢复轨迹，取消订单追平 Base（`18/20`），综合达 `32/40`，但改址澄清仍为 `0/4`。
- **准入结论**：三轮小样本合成 QLoRA 虽改善了部分局部指标，但综合分始终低于 `Base + Full Harness`（32/40 vs 34/40），体现明显的小样本对齐税；据此收敛并锁定 `Base + Full Harness` 进入独立留出终评。

## 4. 地址字段级补强对比（`dev` 20 题改址）

针对漂移后局部地址更新场景，在 `dev` 20 题改址上对比了三种协议（`Qwen3-4B Base`，报告见 [`table2_dev_base_address_compat_patch.md`](../stateful_harness/results/table2_dev_base_address_compat_patch.md)）：
- 原 Full 六字段协议：**16/20**
- 显式局部补丁（`--address-patch`）：**9/20**（小模型对新补丁 schema 泛化较弱）
- 兼容层补丁（`--address-compat-patch`，保持原六字段 schema、服务端提取差异）：**17/20**（恢复了 `dev-23/30/38`）
