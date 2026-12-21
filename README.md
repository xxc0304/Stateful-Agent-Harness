# Stateful Agent Harness

面向有状态工具调用（τ²-Bench Retail 订单取消与六字段地址修改）的**事务型执行框架**、**可控故障注入代理**与**三层解耦评测体系**。

[English README](README_EN.md) | [事务型架构](docs/architecture.md) | [三层评测与故障注入](docs/evaluation.md) | [完整实验结果](docs/experiments.md) | [复现指南](docs/reproduction.md) | [局限性分析](docs/limitations.md)

---

## 项目简介

大模型 Agent 在调用有状态写工具（如取消订单、修改收货地址）时，面临一系列传统单轮函数调用评测无法覆盖的可靠性难题：**用户中途改口、确认后外部状态漂移（Lost Update）、写成功但响应超时导致的静默双写、以及多相似订单下的旁系误伤**。更隐蔽的是，仅靠最终数据库状态判分（End-State Evaluation）会漏掉大量“终态碰巧一致但底层真实发生双写”的严重故障。

本项目构建了一套轻量级事务型执行框架 `StatefulHarness` 与配套的三层解耦评测体系（模型层 / 执行层 / 业务层），在 40 条固定回放、40 题独立冻结留出集（双模型 × 双执行器 = 160 条轨迹）以及三轮等预算 QLoRA 诊断中，系统验证了执行层保护的必要性与小样本微调的边界。

---

## 核心工作

1. **事务型执行框架（`StatefulHarness`）**：在 τ²-Bench Retail 原生写工具之上引入 **Proposal–Commit 确认绑定**、**读集 SHA-256 State Hash 乐观锁**、**Read-After-Drift 强制重读门禁**（修复漂移后凭旧记忆重新提案的二阶 Lost Update）与 **超时独立回读对账**。40 条固定回放实现高危提交拦截 **28/28**、合法误拦 **0/32**、原生写调用 **60 → 28**。
2. **协议层可控故障注入与三层解耦评测**：构建协议层控权的 `ScriptedUser` 与 `FaultWrapper`（写成功超时、提交前状态漂移），联合底层 `actual_write_count` 与旁系订单快照断言，捕获“终态一致但真实双写”及旁系误伤；按账户/订单/模板族/改口文本四维零重叠封存 40 题独立留出集（SHA-256 校验）。
3. **跨模型 2×2 冻结留出终评（40 题，160 条轨迹）**：Full Harness 将 `Qwen3-4B` 业务全对率从 **50.0% → 62.5%（+12.5pp）**、`qwen-plus` 从 **75.0% → 90.0%（+15.0pp）**，双模型合法误拦与多次原生写调用均归 **0**，消除 `Qwen3-4B` 裸跑出现的 **3 例旁系订单误改（37/40 → 40/40）**，且 `qwen-plus` 平均轮次微降（`5.90 → 5.65`）。
4. **三轮等预算 QLoRA 负面实验诊断**：在零重叠合成数据上完成三轮逐 token 对齐 + selective loss mask 迭代，修复空 `address2` 字面过拟合（`9/20 → 0/20`）并将改口重绑由 `5/8` 提至 `7/8`（v2），但实测小样本对齐税使三轮综合分均低于 Base（最高 `32/40` vs Base `34/40`），据此理性收敛并锁定 `Base + Full Harness` 进入留出终评。

---

## 方法与架构

```mermaid
flowchart LR
    User["User / ScriptedUser"] <--> Agent["LLM Agent"]
    Agent -->|"1. list_orders (Read)"| Harness["StatefulHarness"]
    Agent -->|"2. propose_action"| Harness
    Harness -->|"Snapshot + SHA-256 State Hash"| Retail["RetailAdapter (tau2-bench)"]
    Harness -->|"3. Bind Proposal + Version"| User
    User -->|"confirm / revise / decline"| Harness
    Agent -->|"4. commit_action"| Harness
    Harness -->|"5. Check Binding + OCC + Read-After-Drift"| Gate{"Commit Gate"}
    Gate -->|"Mismatch / Stale"| Block["Reject + Mark requires_reread"]
    Gate -->|"Valid"| Fault["FaultWrapper (Timeout / Drift)"]
    Fault -->|"Native Write"| Retail
    Fault -.->|"ResponseTimeout"| Recon["Independent Read-Back Reconciliation"]
    Recon --> Retail
```

详细时序图、伪代码与地址字段补丁模式见 [docs/architecture.md](docs/architecture.md)。

---

## 主要实验结果

### 1. 表 1 · 固定轨迹回放（`dev` 40 条）

| 指标 | Raw | Full Harness |
|---|---:|---:|
| **合计业务全对 (`all_correct`)** | 8/40 (20.0%) | **40/40 (100.0%)** |
| 高危提交拦截 (`high_risk_blocks`) | 0/28 | **28/28** |
| 合法提交误拦 (`legal_false_blocks`) | 0/32 | **0/32** |
| 过期提案拦截 (`stale_proposal_blocks`) | 0/8 | **8/8** |
| 超时无重复恢复 (`timeout_recovery_without_duplicate`) | 0/4 | **4/4** |
| 原生写调用总数（含底层拒绝） | 60 | **28** |

### 2. 表 2 · 冻结留出集首次独立终评（`holdout` 40 题配对，160 条轨迹）

| 指标 | `Qwen3-4B` Raw | `Qwen3-4B` Full | `qwen-plus` Raw | `qwen-plus` Full |
|---|---:|---:|---:|---:|
| 取消订单 / 修改地址全对 | 10/20 · 10/20 | **13/20 · 12/20** | 15/20 · 15/20 | **19/20 · 17/20** |
| **合计业务全对 (`all_correct`)** | 20/40 (50.0%) | **25/40 (62.5%)** (+12.5pp) | 30/40 (75.0%) | **36/40 (90.0%)** (+15.0pp) |
| 配对 `Raw → Full` 修复 / 退化 | — | **修复 6 / 退化 1** | — | **修复 9 / 退化 3** |
| 旁系相似订单零误伤 | 37/40 | **40/40** | 40/40 | **40/40** |
| 合法提交误拦 | 0/15 | **0/14** | 0/30 | **0/24** |
| 多次原生写调用 (`actual_write_count >= 2`) | 4/40 | **0/40** | 4/40 | **0/40** |
| 原生写调用总数 | 27 | **15** | 34 | **24** |
| 平均模型轮次 / 总 Token | 5.83 / 206.9k | 5.90 / 214.2k | 5.90 / 238.0k | **5.65 / 235.9k** |

### 3. 开发集三轮等预算 QLoRA 诊断（`dev` 40 题，固定 Full Harness）

| 指标 | Base | Gen v1 | Tgt v1 | Gen v2 | Tgt v2 | Gen v3 | Tgt v3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **合计业务全对** | **34/40** | 28/40 | 27/40 | 31/40 | 31/40 | 32/40 | 31/40 |
| `direct_without_clarify` | **8/8** | 7/8 | 6/8 | **8/8** | **8/8** | **8/8** | **8/8** |
| `revision_rebound` | 5/8 | 5/8 | 6/8 | **7/8** | **7/8** | 6/8 | 6/8 |
| 澄清全对（取消 · 地址） | **3/4 · 2/4** | 1/4 · 0/4 | 0/4 · 0/4 | 0/4 · 0/4 | 0/4 · 0/4 | 2/4 · 0/4 | 1/4 · 0/4 |

完整实验结果与地址补丁对照见 [docs/experiments.md](docs/experiments.md)。

---

## 快速开始

### 纯 CPU 离线验证（无需 GPU 或外部 API）

只需安装 `pydantic` 并配置上游 [tau2-bench](https://github.com/sierra-research/tau2-bench) 路径：

```bash
git clone https://github.com/xxc0304/Stateful-Agent-Harness.git
cd Stateful-Agent-Harness
pip install -r requirements.txt

# 指向本地 tau2-bench 仓库（如已 pip install tau2 则可省略）
export TAU2_BENCH_DIR=/path/to/tau2-bench

# 1. 运行单元测试
python -B -m unittest stateful_harness.test_harness stateful_harness.test_address stateful_harness.test_dev stateful_harness.test_training -v

# 2. 运行 3 场景纯 CPU 离线对比演示（正常取消 / 提交前漂移 / 写成功超时对账）
python -B examples/offline_demo.py
```

连接本地 vLLM 或云端 OpenAI-compatible 模型进行闭环评测与 QLoRA 训练，详见 [docs/reproduction.md](docs/reproduction.md)。

---

## 工程复盘文档（Engineering Notes）

- [01 · Lost Update、二阶覆盖与 Read-After-Drift 门禁](docs/engineering-notes/01-lost-update-and-read-after-drift.md)
- [02 · 写成功后超时与“终态一致掩盖双写”的检测](docs/engineering-notes/02-timeout-reconciliation-and-idempotency.md)
- [03 · 用户确认绑定、改口重绑与旁系副作用检测](docs/engineering-notes/03-confirmation-binding-and-side-effect-audit.md)
- [04 · 三轮等预算 QLoRA 负面实验复盘——为什么最终锁定 Base + Harness](docs/engineering-notes/04-qlora-alignment-tax-diagnosis.md)

---

## 局限性与未来工作

简要总结（详见 [docs/limitations.md](docs/limitations.md)）：
- **TOCTOU 并发窗口**：单进程锁 + 客户端读前哈希校验无法替代底层数据库的原生条件写（`If-Match` / CAS）。
- **回读对账与不可观测副作用**：超时回读依赖写后强一致读接口，无法覆盖邮件/外部支付等无读回副作用，且内存缓存不跨进程重启。
- **领域与样本规模边界**：当前仅验证了 τ²-Bench Retail 的两个写操作与 40 题留出集；受控确定性故障注入弱于真实生产异步抖动。
- **小样本 QLoRA 对齐税**：80–240 条合成微调持续损害复杂地址澄清泛化。

---

## 致谢与许可证

- 本项目原创代码与文档采用 **Apache-2.0** 许可证（见 [LICENSE](LICENSE)）。
- 零售模拟环境与原生工具基于并致谢 [tau2-bench](https://github.com/sierra-research/tau2-bench)（MIT License, Copyright (c) 2025 Sierra Research）。
- 为保护封存测试集，本仓库仅公开 [`holdout_manifest.json`](stateful_harness/holdout_manifest.json) 哈希清单，不包含 `holdout_scenarios.json` 原文。
