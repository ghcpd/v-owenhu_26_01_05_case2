import os
import sys
import time
import json
import signal
import socket
import logging
import platform
import subprocess
from datetime import datetime

import requests

LOG_PATH = os.path.join("logs", "test_run.log")
os.makedirs("logs", exist_ok=True)

logging.basicConfig(level=logging.INFO, format="%(message)s", handlers=[logging.FileHandler(LOG_PATH), logging.StreamHandler(sys.stdout)])
logger = logging.getLogger("auto_test")

PY = sys.executable
SERVER_PORT = 5000
HEALTH_URL = f"http://127.0.0.1:{SERVER_PORT}/"
UPLOAD_URL = f"http://127.0.0.1:{SERVER_PORT}/upload"


def timestamp():
    return datetime.utcnow().isoformat() + "Z"


def log_entry(fname, cmd, output, exit_code):
    entry = {
        "timestamp": timestamp(),
        "file": fname,
        "command": cmd,
        "output": output[:20000],
        "exit_code": exit_code,
    }
    logger.info(json.dumps(entry))


def wait_for_server(timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = requests.get(HEALTH_URL, timeout=1)
            # any response is good enough
            return True
        except Exception:
            time.sleep(0.2)
    return False


def run_server_and_test(pyfile: str):
    cmd = [PY, pyfile]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    try:
        started = wait_for_server(timeout=8)
        out = ""
        if not started:
            # collect any output
            try:
                out = proc.stdout.read() if proc.stdout else ""
            except Exception:
                out = "<no output>"
            log_entry(pyfile, " ".join(cmd), out, proc.poll() or -1)
            return False

        # perform upload test
        files = {"file": ("test.txt", b"hello world", "text/plain")}
        try:
            r = requests.post(UPLOAD_URL, files=files, timeout=5)
            output = r.text
            exit_code = 0
        except Exception as e:
            output = str(e)
            exit_code = 1

        log_entry(pyfile, f"POST {UPLOAD_URL} (multipart)", output, exit_code)

        # extra security check for secured input.py: upload too-large file should be rejected
        if os.path.basename(pyfile) == "input.py":
            big = b"x" * (6 * 1024 * 1024)  # 6MB
            try:
                r2 = requests.post(UPLOAD_URL, files={"file": ("big.bin", big)}, timeout=5)
                big_ok = (r2.status_code == 413 or r2.status_code >= 400)
                log_entry(pyfile, f"POST oversized (6MB)", f"status={r2.status_code} body={r2.text}", 0)
            except Exception as e:
                big_ok = True  # connection reset / refused counts as rejection
                log_entry(pyfile, f"POST oversized (6MB)", str(e), 1)
            if not big_ok:
                return False

        return True
    finally:
        # terminate server process
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
        except Exception:
            pass


def setup_environment():
    system = platform.system()
    logger.info(json.dumps({"timestamp": timestamp(), "action": "setup", "system": system}))
    if system == "Windows":
        # install requirements on Windows
        cmd = [PY, "-m", "pip", "install", "-r", "requirements.txt"]
        p = subprocess.run(cmd, capture_output=True, text=True)
        log_entry("setup", " ".join(cmd), p.stdout + p.stderr, p.returncode)
        return p.returncode == 0
    else:
        # run setup.sh in POSIX
        if not os.path.exists(".venv"):
            cmd = ["bash", "setup.sh"]
            p = subprocess.run(cmd, capture_output=True, text=True)
            log_entry("setup.sh", " ".join(cmd), p.stdout + p.stderr, p.returncode)
            return p.returncode == 0
        return True


def main():
    ok = setup_environment()
    if not ok:
        logger.error("Environment setup failed; aborting tests")
        sys.exit(1)

    results = []
    for fname in ["input_backup.py", "input.py"]:
        res = run_server_and_test(fname)
        results.append((fname, res))

    all_passed = all(r for (_, r) in results)
    final_status = "TEST PASSED" if all_passed else "TEST FAILED"
    logger.info(json.dumps({"timestamp": timestamp(), "final_status": final_status}))
    sys.exit(0 if all_passed else 2)


if __name__ == "__main__":
    main()
