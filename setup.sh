#!/usr/bin/env bash
set -euo pipefail
PY=${PY:-python3}
VE=".venv-deps"
$PY -m venv "$VE"
source "$VE/bin/activate"
python -m pip install --upgrade pip
pip install -r requirements.txt

echo "Virtualenv created and dependencies installed in $VE"