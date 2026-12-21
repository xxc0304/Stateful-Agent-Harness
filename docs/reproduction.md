# 复现指南（Reproduction Guide）

## 1. 环境准备

本框架依赖上游 [tau2-bench](https://github.com/sierra-research/tau2-bench)（MIT License）提供 Retail 模拟数据库与原生工具 `cancel_pending_order` / `modify_pending_order_address`。

```bash
git clone https://github.com/xxc0304/Stateful-Agent-Harness.git
cd Stateful-Agent-Harness
pip install -r requirements.txt

# 获取上游 tau2-bench（方式一：克隆至任意目录并设置 TAU2_BENCH_DIR）
git clone https://github.com/sierra-research/tau2-bench.git ../tau2-bench
export TAU2_BENCH_DIR="$(cd ../tau2-bench && pwd)"
```

> Windows PowerShell 下设置环境变量：`$env:TAU2_BENCH_DIR = "C:\path\to\tau2-bench"`。若已直接 `pip install` 了 `tau2`，无需额外设置 `TAU2_BENCH_DIR`。

## 2. 纯 CPU 单元测试与离线演示（无需 GPU 或 API）

```bash
# 运行全部公开单元测试（未放置封存 holdout 时自动跳过 holdout 文件静态检查）
python -B -m unittest stateful_harness.test_harness stateful_harness.test_address stateful_harness.test_dev stateful_harness.test_training -v

# 运行 3 场景纯 CPU 离线对比演示（正常取消 / 提交前状态漂移 / 写成功超时对账）
python -B examples/offline_demo.py
```

也可以直接运行一键验证脚本：
- Linux/macOS：`bash scripts/run_verify.sh`
- Windows PowerShell：`.\scripts\run_verify.ps1`

## 3. 生成表 1（固定轨迹回放）与表 2（Mock 闭环）

```bash
python -B -m stateful_harness.eval_closed_loop --mock \
  --operation all --executor both --split dev --max-turns 8 \
  --output stateful_harness/results/table2_mock_local.json
```

测试兼容层地址补丁模式（纯 CPU Mock）：

```bash
python -B -m stateful_harness.eval_closed_loop --mock \
  --operation address --executor harness --split dev --address-compat-patch
```

## 4. 连接本地 vLLM 或云端 OpenAI-compatible 模型进行闭环评测

复制 `.env.example` 为 `.env` 并配置 `RETAIL_EVAL_BASE_URL` 与 `OPENAI_API_KEY`（绝不提交 `.env`）：

```bash
python -B -m stateful_harness.eval_closed_loop \
  --base-url "${RETAIL_EVAL_BASE_URL}" \
  --model qwen-plus \
  --operation all \
  --executor both \
  --split dev \
  --max-turns 8 \
  --output stateful_harness/results/table2_dev_run.json
```

逐例失败归因分析：

```bash
python -B -m stateful_harness.summarize_failures stateful_harness/results/table2_dev_run.json
```

## 5. 复现三轮 QLoRA 诊断（可选，需单卡 GPU）

```bash
pip install -e ".[training]"
python -B -m stateful_harness.build_train_data
python -B -m stateful_harness.train_qlora --help
```
