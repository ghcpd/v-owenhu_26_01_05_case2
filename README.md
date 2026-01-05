# Dependency security hardening for `input.py`

## Overview ✅
This workspace contains an audited and hardened version of `input.py` plus supporting artifacts to reproduce, test, and verify dependency-related security fixes.

Files added/changed
- `input_backup.py` — original source (unchanged) for comparison
- `input.py` — hardened, secure implementation
- `report.json` — structured dependency-security audit and remediation details
- `requirements.txt` — pinned dependencies for reproducible installs
- `Dockerfile` — container image to run the app
- `setup.sh` — creates a virtualenv and installs dependencies (Linux/macOS)
- `run_test.sh` / `run_test.bat` — convenience wrappers to run `auto_test.py`
- `auto_test.py` — automatic environment detection, run & validation script (writes `logs/test_run.log`)
- `logs/test_run.log` — runtime logs (created after tests)


## Summary of dependency security risks (brief)
- Disabled TLS verification in `requests` (critical) — fixed to enforce verification + timeout.
- JWT decoding with signature verification disabled (critical) — fixed to enforce verification and require a secret.
- Use of `pickle` to persist uploaded data (high) — replaced by safe atomic raw-bytes write.
- Unrestricted Flask file uploads (medium) — added size limits and secure filename handling.
- `yaml.load` usage (low) — switched to `yaml.safe_load` with validation.
- Unpinned dependencies (low) — added `requirements.txt`.


## How to set up the environment
Linux / macOS
1. bash setup.sh
2. (Optional) activate the venv: `. .venv/bin/activate`

Windows
1. python -m pip install -r requirements.txt

Docker
1. docker build -t secure-input .
2. docker run -p 5000:5000 secure-input


## How to run tests
- Quick (Linux/macOS): `./run_test.sh`
- Quick (Windows): `run_test.bat`

What `auto_test.py` does
- Detects OS and prepares environment
- Starts `input_backup.py` and `input.py` in turn, posts a small file to `/upload`
- Validates that both accept valid uploads and that `input.py` rejects oversized uploads
- Logs all activity to `logs/test_run.log` with timestamps and exit codes


## Interpreting logs (`logs/test_run.log`)
Each log entry is JSON with these fields:
- `timestamp` — UTC timestamp
- `file` — file executed (`input_backup.py` or `input.py`)
- `command` — the executed command
- `output` — captured stdout/stderr or HTTP response body
- `exit_code` — process/command exit code

Final status lines contain `TEST PASSED` or `TEST FAILED`.


## Environment variables / runtime configuration 🔧
- `JWT_SECRET` — required by `input.py` to safely decode JWTs (if you use `parse_token`)
- `MAX_UPLOAD_SIZE` — max upload size in bytes (default 5MB)
- `CACHE_DIR` — directory where uploaded files are stored (defaults to system temp)
- `REQUESTS_TIMEOUT` — HTTP request timeout in seconds (default 5.0)


## Recommendations / next steps 💡
- Add automated dependency scanning (Dependabot, pip-audit, GitHub Advanced Security).
- Pin transitive dependencies in CI and run regular security updates.
- Avoid pickle for persisted data and prefer safe serialization formats.


---
If you want, I can also open a PR with these changes or run the tests for you now. (Say "run tests".)
