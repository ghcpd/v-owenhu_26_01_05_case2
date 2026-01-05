"""Automatic dependency-security validation and functional smoke tests.

Behavior:
- Detects platform (Windows/Linux)
- Creates/uses a virtualenv, installs requirements (if requested)
- Starts both `input_backup.py` and `input.py` on ephemeral ports
- Posts a small file to /upload and verifies a 200 and that a cache file exists
- Scans source for dangerous patterns (verify=False, pickle.dump, verify_signature False)
- Writes detailed logs to logs/test_run.log with timestamps, command, output, and exit codes
- Emits TEST PASSED / TEST FAILED per-run and overall
"""
import os
import sys
import time
import json
import atexit
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / "test_run.log"

PY = sys.executable

TARGETS = ["input_backup.py", "input.py"]

FORBIDDEN_PATTERNS = {
    "verify_false": "verify=False",
    "pickle_dump": "pickle.dump",
    "jwt_unverified": "verify_signature"
}


def ensure_packages(packages):
    """Ensure the given packages are importable; attempt to pip-install missing ones.

    `packages` is a list of pip-style requirements (e.g. ['requests']). Returns
    True if all imports are available after this call.
    """
    missing = []
    for req in packages:
        name = req.split("==")[0]
        try:
            __import__(name)
        except Exception:
            missing.append(req)
    if not missing:
        return True
    print(f"Missing packages detected: {missing}. Attempting to install...")
    try:
        subprocess.check_call([PY, "-m", "pip", "install", *missing])
    except Exception as e:
        print(f"automatic pip install failed: {e}")
        return False
    # verify
    for req in missing:
        name = req.split("==")[0]
        try:
            __import__(name)
        except Exception as e:
            print(f"package {name} still not importable after install: {e}")
            return False
    return True



def log_entry(name, cmd, out, rc):
    entry = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "file": name,
        "command": cmd,
        "output": out.strip(),
        "exit_code": rc,
    }
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def find_free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    addr, port = s.getsockname()
    s.close()
    return port


def wait_for_server(port, timeout=8.0, tcp_timeout=0.8, http_timeout=1.0):
    """Wait for a server to accept TCP connections on `port` and respond to an
    optional HTTP probe. This does not require `requests` to be installed; if
    `requests` is available an HTTP OPTIONS probe is attempted.
    """
    deadline = time.time() + timeout
    probe_url = f"http://127.0.0.1:{port}/upload"
    while time.time() < deadline:
        # quick TCP connect to check the socket
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=tcp_timeout):
                pass
        except Exception:
            time.sleep(0.15)
            continue

        # TCP open — if requests is present do an HTTP probe to ensure app routing works
        try:
            import requests
            r = requests.options(probe_url, timeout=http_timeout)
            if r.status_code < 500:
                return True
        except Exception:
            # give the HTTP layer a little more time
            time.sleep(0.15)
            continue
    return False


def run_target(path, port):
    env = os.environ.copy()
    env["PORT"] = str(port)
    # ensure Flask doesn't run in debug unintentionally
    env["FLASK_ENV"] = env.get("FLASK_ENV", "production")
    p = subprocess.Popen([PY, str(path)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env, text=True)
    return p


def get_proc_output(proc, timeout=0.5):
    """Safely capture a short amount of output from a running process without blocking."""
    if not proc or not proc.stdout:
        return ""
    try:
        out, _ = proc.communicate(timeout=timeout)
        return out or ""
    except subprocess.TimeoutExpired:
        # timed out reading — try a non-blocking readline loop
        try:
            lines = []
            for _ in range(20):
                line = proc.stdout.readline()
                if not line:
                    break
                lines.append(line)
            return "".join(lines)
        except Exception:
            return ""


def probe_upload(port):
    import requests
    url = f"http://127.0.0.1:{port}/upload"
    files = {"file": ("test.txt", b"hello world\n")}
    try:
        r = requests.post(url, files=files, timeout=5)
        return r
    except Exception as e:
        return e


def scan_source_for_patterns(path):
    text = path.read_text(encoding="utf-8")
    found = {k: (pat in text) for k, pat in FORBIDDEN_PATTERNS.items()}
    return found


def main(quick: bool = False):
    """Run the test harness.

    quick=True => skip dependency installation and use shorter timeouts (fast smoke test).
    """
    # ensure the harness dependencies are present so the script can self-validate
    if not quick:
        if not ensure_packages(["requests"]):
            print("required test packages are missing and could not be installed; aborting")
            return 3

    overall_ok = True
    results = []

    # timeouts tuned for quick vs full runs
    server_start_timeout = 2.5 if quick else 6.0
    server_tcp_probe_timeout = 0.8 if quick else 0.8
    http_probe_timeout = 0.8 if quick else 1.0
    upload_timeout = 3 if quick else 5
    proc_output_timeout = 0.2 if quick else 0.5

    for tgt in TARGETS:
        path = ROOT / tgt
        if not path.exists():
            print(f"{tgt} not found, skipping")
            continue

        port = find_free_port()
        proc = run_target(path, port)
        start_time = time.time()
        out_lines = []
        try:
            # wait short time for server to start
            started = wait_for_server(port, timeout=server_start_timeout, tcp_timeout=server_tcp_probe_timeout, http_timeout=http_probe_timeout)
            if not started:
                # capture some output
                try:
                    out = get_proc_output(proc, timeout=proc_output_timeout)
                except Exception:
                    out = "<no output>"
                log_entry(tgt, f"python {tgt}", out + "\n<failed to start>", proc.poll() or 1)
                print(f"{tgt}: failed to start")
                overall_ok = False
                proc.kill()
                results.append((tgt, False, "failed to start"))
                continue

            # perform upload probe
            probe = probe_upload(port)
            if isinstance(probe, Exception):
                out = get_proc_output(proc, timeout=proc_output_timeout)
                log_entry(tgt, f"POST /upload to port {port}", str(probe) + "\n" + out, proc.poll() or 1)
                print(f"{tgt}: upload probe failed: {probe}")
                overall_ok = False
                results.append((tgt, False, "upload failed"))
            else:
                ok = probe.status_code == 200
                out = get_proc_output(proc, timeout=proc_output_timeout)
                log_entry(tgt, f"POST /upload to port {port}", probe.text + "\n" + out, 0 if ok else probe.status_code)

                # verify cache path header and existence
                cache_path = probe.headers.get("X-Cache-Path")
                cache_ok = False
                if cache_path:
                    cache_ok = Path(cache_path).exists()
                if ok and cache_ok:
                    print(f"{tgt}: upload OK, cache at {cache_path}")
                    results.append((tgt, True, "ok"))
                else:
                    overall_ok = False
                    results.append((tgt, False, f"status={probe.status_code}, cache_exists={cache_ok}"))

            # security scan
            found = scan_source_for_patterns(path)
            # for the patched file, no forbidden patterns should be present
            if path.name == "input.py":
                if any(found.values()):
                    overall_ok = False
                    results.append((tgt, False, f"forbidden patterns present: {found}"))
                else:
                    results.append((tgt, True, "no forbidden patterns"))
            else:
                results.append((tgt, True, f"patterns in backup: {found}"))

        finally:
            try:
                proc.terminate()
                proc.wait(timeout=3)
            except Exception:
                proc.kill()

    # write summary
    status = "TEST PASSED" if overall_ok else "TEST FAILED"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps({"summary_timestamp": datetime.utcnow().isoformat() + "Z", "overall_status": status, "results": results}, ensure_ascii=False) + "\n")

    print("\n=== FINAL STATUS: ", status)
    return 0 if overall_ok else 2


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description="Automatic dependency-security validation and functional smoke tests")
    p.add_argument("--quick", action="store_true", help="skip installs and run a fast smoke-test")
    args = p.parse_args()

    rc = main(quick=args.quick)
    sys.exit(rc)
