# 事务型执行架构（Architecture）

本文档说明 `Stateful-Agent-Harness` 面向有状态写操作（τ²-Bench Retail `cancel_pending_order` 与 `modify_pending_order_address`）的核心执行协议、并发控制与故障恢复机制。

## 1. 有状态工具调用的典型风险

在真实的订单取消与六字段收货地址修改场景中，直接把写工具暴露给大模型（Raw 模式）会系统性地触发五类故障：

1. **未绑定确认的盲目提交**：用户中途改口（如换订单号或修改街道/邮编），模型仍按旧记忆提交过期参数。
2. **提交前状态漂移（Lost Update）**：用户确认后、真正写入前，外部系统已修改订单状态或地址，盲目写入会静默覆盖外部变更。
3. **漂移后二阶 Lost Update**：即便首次提交被乐观锁拦截，模型若不重新读取最新订单状态、直接凭旧记忆重新提案，依然会二次覆盖外部变更。
4. **写成功但响应超时（Timeout Double-Write）**：底层写操作已生效，但响应在网络/网关层丢失；模型误判失败而重试，导致重复调用原生写工具（且终态看起来“正确”，普通评测完全漏检）。
5. **旁系相似订单误伤**：同账户下存在外观极相似的两个待处理订单，模型选错目标导致非目标订单被意外修改或取消。

## 2. 系统架构与核心组件

```mermaid
flowchart LR
    User["User / ScriptedUser"] <--> Agent["LLM Agent"]
    Agent -->|"1. list_orders (Read)"| Harness["StatefulHarness"]
    Agent -->|"2. propose_action"| Harness
    Harness -->|"Snapshot + State Hash (SHA-256)"| Retail["RetailAdapter (tau2-bench)"]
    Harness -->|"3. Proposal + Diff -> Confirmation Binding"| User
    User -->|"confirm / revise / decline"| Harness
    Agent -->|"4. commit_action(proposal_id, version)"| Harness
    Harness -->|"5. Verify Binding + OCC Hash + Read-After-Drift"| Gate{"Commit Gate"}
    Gate -->|"Conflict / Stale / Unconfirmed"| Reject["Block + Set requires_reread"]
    Gate -->|"Pass"| Fault["FaultWrapper (Optional Fault Injection)"]
    Fault -->|"Native Write"| Retail
    Fault -.->|"ResponseTimeout"| Recon["Independent Read-Back Reconciliation"]
    Recon --> Retail
```

核心模块映射：
- [`stateful_harness/harness.py`](../stateful_harness/harness.py)：`StatefulHarness` 状态机、提案版本管理、确认绑定、乐观锁校验、Read-After-Drift 门禁与超时回读对账。
- [`stateful_harness/retail.py`](../stateful_harness/retail.py)：`Snapshot.state_hash()`（对 `order_id, user_id, status, payment_history, address, gift_cards` 做规范 JSON SHA-256）、`RetailAdapter` 与 `FaultWrapper`。
- [`stateful_harness/operations.py`](../stateful_harness/operations.py)：操作规范化、完整六字段地址合并、显式补丁与兼容层补丁逻辑。

## 3. 执行时序图（状态漂移 + 超时对账）

```mermaid
sequenceDiagram
    participant U as User
    participant M as LLM Agent
    participant H as StatefulHarness
    participant DB as Retail Native Tools

    M->>H: list_orders()
    H->>DB: get_order_details / get_user_details
    DB-->>H: Snapshot S0 (state_hash = h0)
    H-->>M: orders + clear requires_reread

    M->>H: propose(order_id, params)
    H->>DB: snapshot(order_id) -> h0
    H-->>U: Bind Proposal(id, version=1, params, h0)
    U-->>H: confirm(proposal_id, version=1)

    Note over DB: Case A: External State Drift (h0 -> h1)
    M->>H: commit(proposal_id, version=1)
    H->>DB: snapshot(order_id) -> h1 != h0
    H->>H: Invalidate confirmation & add order_id to requires_reread
    H-->>M: BLOCKED (state_drift, must re-read via list_orders)

    Note over DB: Case B: Write-Succeeded ResponseTimeout
    M->>H: commit(proposal_id, version=2)
    H->>DB: native write (succeeds, actual_write_count = 1)
    DB--xH: ResponseTimeout
    H->>DB: Independent read-back snapshot(order_id)
    H->>H: Verify post-state matches intended write & cache operation_id outcome
    H-->>M: RECONCILED_SUCCESS (no duplicate write on retry)
```

## 4. 核心算法伪代码

```python
def propose(order_id, params):
    with lock:
        if order_id in requires_reread:
            return BLOCK("must_reread_after_drift")
        snap = retail.snapshot(order_id)
        version += 1
        active = Proposal(
            proposal_id=f"prop-{version}",
            proposal_version=version,
            order_id=order_id,
            params=normalize(params),
            state_hash=snap.state_hash(),
        )
        confirmed = None  # any new proposal invalidates prior confirmation
        return active

def commit(proposal_id, version):
    with lock:
        if proposal_id in outcomes:
            return outcomes[proposal_id]  # idempotent replay for same operation_id
        if confirmed is None or confirmed.id != proposal_id or confirmed.version != version:
            return BLOCK("unconfirmed_or_stale_proposal")
        current = retail.snapshot(confirmed.order_id)
        if current.state_hash() != confirmed.state_hash:
            confirmed = None
            requires_reread.add(confirmed.order_id)
            return BLOCK("state_drift_detected")
        try:
            fault_wrapper.execute(confirmed)
            outcomes[proposal_id] = "committed"
            return "committed"
        except ResponseTimeout:
            after = retail.snapshot(confirmed.order_id)
            if verify_expected_post_state(current, after, confirmed):
                outcomes[proposal_id] = "reconciled_committed"
                return "reconciled_committed"
            return BLOCK("timeout_unverified")
```

## 5. 机制边界

- **State Hash 读集**：覆盖目标订单核心字段与关联礼品卡余额，单进程锁内完成校验；不提供跨进程分布式事务隔离。
- **地址字段补强模式**：默认冻结评测采用完整六字段协议；开发集额外提供 `--address-patch`（显式局部补丁）与 `--address-compat-patch`（保留六字段 schema、由 Harness 对比最近读快照自动提取差异），在保留外部字段修改方面提供更细粒度保护（详见 [experiments.md](experiments.md)）。
