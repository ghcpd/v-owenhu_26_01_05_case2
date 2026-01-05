@echo off
python -m venv .venv-deps
.venv-deps\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python auto_test.py
type logs\test_run.log
