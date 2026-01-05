@echo off
if not exist logs mkdir logs
python auto_test.py > logs\auto_test_stdout.log 2>&1
type logs\auto_test_stdout.log
