# Stateful Agent Harness

A transactional execution harness, controlled fault-injection proxy, and three-layer evaluation suite for stateful LLM tool calling on **τ²-Bench Retail** (`cancel_pending_order` and `modify_pending_order_address`).

[中文主文档](README.md) | [Architecture (ZH)](docs/architecture.md) | [Evaluation (ZH)](docs/evaluation.md) | [Experiments (ZH)](docs/experiments.md) | [Reproduction (ZH)](docs/reproduction.md) | [Limitations (ZH)](docs/limitations.md)

---

## Highlights

1. **Transactional Execution Harness (`StatefulHarness`)**: Wraps native Retail write tools with **Proposal–Commit confirmation binding**, **read-set SHA-256 state-hash optimistic concurrency control**, a **Read-After-Drift re-read gate** (preventing second-order Lost Updates), and **independent read-back timeout reconciliation**. On 40 fixed replay trajectories: **28/28** high-risk blocks, **0/32** false blocks, native write calls **60 → 28**, and business accuracy **8/40 → 40/40**.
2. **Controlled Fault Injection & Three-Layer Evaluation**: Decouples Model, Execution, and Business layers with scripted user control (`ScriptedUser`) and `FaultWrapper` (write-succeeded timeouts, pre-commit state drift). Tracks `actual_write_count` (including rejected native writes) and sibling-order snapshots to catch silent double-writes masked by identical end states.
3. **Cross-Model 2×2 Sealed Holdout Evaluation (40 cases, 160 trajectories)**:
   - **`Qwen3-4B`**: Business `all_correct` **50.0% → 62.5% (+12.5pp)**; eliminates all 3 sibling-order corruptions (**37/40 → 40/40**); multi-write incidents **4/40 → 0/40**; false blocks **0/14**.
   - **`qwen-plus`**: Business `all_correct` **75.0% → 90.0% (+15.0pp)**; multi-write incidents **4/40 → 0/40**; false blocks **0/24**; average turns **5.90 → 5.65**.
4. **Transparent Negative QLoRA Study**: Across three equal-budget QLoRA iterations on zero-overlap synthetic data, fixing empty `address2` literal overfitting (`9/20 → 0/20`) and adding turn-weighted loss improved local metrics (`revision_rebound` `5/8 → 7/8` in v2), yet small-sample alignment tax kept overall `dev` accuracy below `Base + Full Harness` (`32/40 vs 34/40`), motivating locking `Base + Full Harness` for the holdout evaluation.

## Quick Start (Pure CPU)

```bash
git clone https://github.com/xxc0304/Stateful-Agent-Harness.git
cd Stateful-Agent-Harness
pip install -r requirements.txt
export TAU2_BENCH_DIR=/path/to/tau2-bench

python -B -m unittest stateful_harness.test_harness stateful_harness.test_address stateful_harness.test_dev stateful_harness.test_training -v
python -B examples/offline_demo.py
```

## License & Attribution

Original code and documentation are licensed under **Apache-2.0**. Retail simulation environments and native tools depend on [tau2-bench](https://github.com/sierra-research/tau2-bench) (MIT License, Sierra Research). Sealed holdout scenario payloads (`holdout_scenarios.json`) are excluded from the public repository; integrity metadata is preserved in `stateful_harness/holdout_manifest.json`.
