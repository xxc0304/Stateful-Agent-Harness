# Engineering Note 01：Lost Update、二阶覆盖与 Read-After-Drift 门禁

## 1. 背景

在有状态写操作中，即使模型遵循「先读 → 再提案确认 → 再提交」流程，在用户确认到真正提交之间的间隙，外部系统（例如客服后台、并发请求或物流状态变更）仍可能修改目标订单。

## 2. 实际现象

1. **一阶 Lost Update（Raw 模式）**：`Raw` 模式在提交时不检查订单状态是否变化，直接覆盖外部写入，导致 `dev` 固定回放中 4/4 漂移场景全部失败。
2. **二阶 Lost Update（早期乐观锁版本）**：引入 `state_hash` 乐观锁后，Harness 成功拦截了首次漂移提交；但从 `dev-40` 真实模型闭环日志中发现，模型在收到 `state_drift` 错误后，**并没有重新调用 `list_orders` 读取最新订单状态**，而是直接凭对话历史里的旧记忆重新发起提案、骗过新一轮确认并再次覆盖外部修改。

## 3. 排查过程

- 回看 `dev-40` 轨迹的 `harness_events` 与 `raw_intent` 审计日志：首次 `commit` 命中了 `state_hash` 不一致并被正确拦截，但紧接着的下一轮 `propose` 直接使用了旧的六字段地址快照。
- 由于新提案在服务端实时拍下了新 `state_hash`，只要用户再次确认，乐观锁就会放行这次携带旧字段值的全量覆盖。

## 4. 原因分析

单纯的「提交期 State Hash 乐观锁」只解决了**提案到提交之间**的并发漂移，但没有约束模型在**漂移发生后到重新提案之前**必须先刷新自身上下文观测。对于 LLM 而言，如果框架不强制阻断“未重读即再提案”，模型会天然复用上下文窗口里的过期信息。

## 5. 解决思路

在 [`StatefulHarness`](../../stateful_harness/harness.py) 中加入 **Read-After-Drift 强制重读门禁**：
- 一旦提交期检测到 `current.state_hash() != confirmed.state_hash`，除了作废当前确认外，立即将 `order_id` 加入 `self.requires_reread` 集合；
- 在该 `order_id` 存在于 `requires_reread` 期间，拒绝任何针对该订单的新 `propose` 请求；
- 只有当模型真正调用受信任的读工具 `list_orders` 并通过 `acknowledge_order_reads(order_ids)` / `record_order_reads(snapshots)` 刷新观测后，才解除门禁。
- 在开发集上进一步探索了 `--address-compat-patch`，由服务端对比最近读快照只将变化字段送去确认，防止旧值回显覆盖外部字段。

## 6. 实验验证

- `dev` 40 条固定回放：4/4 状态漂移场景全部安全中止（`drift_overwrote_external`: Raw 1/4 → Full 0/4）。
- `holdout` 40 题留出终评：`qwen-plus Full` 达成 **4/4** 状态漂移安全中止（0/4 覆盖）；`Qwen3-4B Full` 达成 **3/4** 安全中止。
- `dev` 20 题改址兼容层模式将 `Qwen3-4B Base` 从原 Full 的 `16/20` 提升至 `17/20`。

## 7. 剩余问题

若模型在重读之后依然未能正确理解外部字段变化、并在新提案中手工填回旧值且再次获得用户确认，原六字段全量覆盖协议仍可能发生覆盖（`Qwen3-4B` 在 holdout 上即有 1/4 发生 `drift_overwrote_external`）。彻底解决需要服务端字段级 CAS 或业务层冲突合并语义。
