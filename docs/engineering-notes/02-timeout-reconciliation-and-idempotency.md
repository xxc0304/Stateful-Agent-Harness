# Engineering Note 02：写成功后超时与“终态一致掩盖双写”的检测

## 1. 背景

分布式工具调用中最棘手的异常不是“明确报错”，而是**不确定失败（Ambiguous Failure）**：底层写操作已经在服务端提交成功，但响应在返回途中超时丢失。

## 2. 实际现象

在 `dev` 40 条固定回放的 4 条 `write_succeeded_timeout` 故障轨迹中（2 条取消订单 + 2 条修改收货地址）：
- **表面终态极具欺骗性**：在 2 条修改地址超时轨迹中，`Raw` 模式与 `Full Harness` 最终得到的数据库收货地址**完全一致**。
- **真实底层调用暴露双写**：检查 `RetailAdapter.actual_write_count`（包含被底层拒绝的调用）后发现，`Raw` 模式在收到超时异常后盲目重试，导致每条轨迹的 `actual_write_count = 2`（总写调用 60 次），而 `Full Harness` 仅为 `1`（总写调用 28 次）。

## 3. 排查过程

- 在 [`retail.py`](../../stateful_harness/retail.py) 中给 `RetailAdapter` 增加 `actual_write_count` 计数器，并在 `FaultWrapper` 中精确模拟「先执行真实写、再抛 `ResponseTimeout`」。
- 在 `test_dev.py` 的 `test_raw_reaches_native_tool_twice_after_timeout` 回归测试中，确认 Raw 模式第二次调用撞上底层 `native_rejected`，而 Full 模式通过回读对账直接恢复，未发生第二次原生写。

## 4. 原因分析

仅比较任务结束时的数据库快照（End-State Evaluation）对幂等/双写故障是**盲视**的：
- 对于地址修改，两次提交相同地址后终态看起来完全正确，但实际上产生了冗余写调用；
- 对于订单取消，第二次调用被底层拒掉后终态仍是 `cancelled`，但生产中若涉及扣款/退款/发券等非幂等操作，二次调用会直接造成资损。

## 5. 解决思路

1. **执行层：超时独立回读对账（Timeout Reconciliation）**：捕获 `ResponseTimeout` 后不盲目重试，而是立即调用只读接口 `snapshot(order_id)`，核对目标订单状态、退款记录、礼品卡余额或六字段地址是否已严格匹配本次提案预期（见 `cancellation_verified` 等校验函数）。若已生效，将 `operation_id` 记为已提交并缓存结果，后续同提案重试直接幂等返回。
2. **评测层：联合底层写计数判分**：在业务层断言中将 `actual_write_count` 纳入 `all_correct` 硬性约束，任何 `actual_write_count >= 2` 均判为失败。

## 6. 实验验证

- 表 1 固定回放（`dev` 40 条）：超时无重复恢复从 Raw `0/4` 提升至 Full **`4/4`**，原生写调用总数从 `60` 降至 **`28`**。
- 表 2 独立留出集（`holdout` 40 题，160 轨迹）：
  - `Qwen3-4B`：触发超时 2/2 全部无重复恢复（Raw 0/2），多次写调用从 `4/40` 降至 **`0/40`**；
  - `qwen-plus`：触发超时 4/4 全部无重复恢复（Raw 0/4），多次写调用从 `4/40` 降至 **`0/40`**。

## 7. 剩余问题

回读对账依赖写后读强一致且仅在同进程内存缓存中生效；对于不可观测副作用（如发送通知、外部非幂等支付网关）或进程崩溃重启场景，仍需下游原生的持久化幂等键（`Idempotency-Key`）。
