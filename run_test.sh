#!/usr/bin/env bash
set -euo pipefail
DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$DIR/.venv-deps/bin/activate" || { echo "activate .venv-deps first (run setup.sh)"; exit 1; }
python auto_test.py

echo "--- test log (last 200 lines) ---"
tail -n 200 logs/test_run.log || true
