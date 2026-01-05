#!/usr/bin/env bash
set -euo pipefail
mkdir -p logs
python auto_test.py | tee logs/auto_test_stdout.log
