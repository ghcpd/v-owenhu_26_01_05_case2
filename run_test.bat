@echo off
python auto_test.py
if %ERRORLEVEL% EQU 0 (
  echo TESTS PASSED
) else (
  echo TESTS FAILED
)
