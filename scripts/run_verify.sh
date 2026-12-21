#!/usr/bin/env bash
set -euo pipefail
python -B -m unittest stateful_harness.test_harness stateful_harness.test_address stateful_harness.test_dev stateful_harness.test_training -v
python -B examples/offline_demo.py
