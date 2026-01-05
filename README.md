# Dependency Security Audit and Mitigations ✅

## Overview
This workspace contains the audited `input.py` and supporting files produced to mitigate dependency-related security issues and to validate the fixes automatically.

Files generated:
- `input_backup.py` — original (unmodified) version of `input.py` (backup).
- `input.py` — secured version with fixes for unsafe dependency usage and safer upload handling.
- `report.json` — structured report of findings and mitigations.
- `requirements.txt` — pinned dependency versions for reproducible testing.
- `Dockerfile`, `setup.sh` — environment setup artifacts.
- `run_test.sh`, `run_test.bat` — convenience scripts to run tests.
- `auto_test.py` — automatic test harness that detects platform, sets up environment, runs security checks against both `input_backup.py` and `input.py`, and writes logs to `logs/test_run.log`.
- `logs/test_run.log` — test run logs (created by running `auto_test.py`).

## Summary of Identified Risks
- YAML: `yaml.load` used with `FullLoader` — replaced with `yaml.safe_load` to avoid arbitrary object construction (medium).
- Requests: `requests.get(..., verify=False)` — removed, now verifying TLS with timeout to avoid MITM and DoS (high).
- JWT: decoding performed with signature verification disabled — now requires explicit verification key and algorithms (critical).
- Pickle: pickling user content to disk — replaced with safe atomic writes; avoid pickle for untrusted input (high).
- Upload handling: no file size checks and fixed path for cache — now enforces size limits and uses system temp directory and atomic writes (medium).

## Setup Instructions
Linux / macOS:
1. Make the setup script executable: `chmod +x setup.sh`
2. Run: `./setup.sh`

Windows:
1. Install dependencies: `python -m pip install -r requirements.txt`

## Running Tests
- Linux / macOS: `./run_test.sh` (this will run `auto_test.py` and produce logs in `logs/test_run.log`)
- Windows: `run_test.bat`

`auto_test.py` will:
- Detect the OS and prepare the environment using `setup.sh` or pip.
- Run a series of static and dynamic checks against `input_backup.py` and `input.py`.
- Append timestamped JSON entries to `logs/test_run.log` with the command executed, output, and exit code.
- Print `TEST PASSED` or `TEST FAILED` for each module run, and will exit with non-zero status if the secured `input.py` checks fail.

## Interpreting Logs
Open `logs/test_run.log` — each line is a JSON object with:
- `timestamp` — when the check ran
- `file` — module tested
- `command` — command executed
- `output` — full captured output
- `exit_code` — process exit code

A `TEST PASSED` status indicates a zero exit code from the security checks for the given file.

## Notes
- The secure `input.py` keeps the original functionality (file upload and helper functions) while eliminating exploitable behavior tied to dependencies.
- For production use, further additions are recommended (e.g., authentication, deployment safety, runtime configuration, and more granular file type validation).

