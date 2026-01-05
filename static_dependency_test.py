import os
import sys
import json
from datetime import datetime

LOG_PATH = os.path.join("logs", "test_run.log")

checks = [
    {
        "id": "no-requests-verify-false",
        "description": "requests must not disable TLS verification",
        "must_not_contain": ["verify=False"],
        "must_contain": ["verify=True", "timeout=REQUESTS_TIMEOUT"]
    },
    {
        "id": "jwt-verify-enforced",
        "description": "jwt.decode must verify signatures",
        "must_not_contain": ["verify_signature", "options={"],
        "must_contain": ["JWT_SECRET", "algorithms=JWT_ALGORITHMS", "jwt.decode("]
    },
    {
        "id": "no-pickle-for-uploads",
        "description": "pickle must not be used for persisting uploaded/untrusted data",
        "must_not_contain": ["pickle.dump", "pickle.load", "pickle.loads", "pickle.dumps"],
        "must_contain": ["cache_bytes", "os.replace"]
    },
    {
        "id": "yaml-safe-load",
        "description": "use yaml.safe_load for untrusted YAML",
        "must_not_contain": ["yaml.load("],
        "must_contain": ["yaml.safe_load"]
    },
    {
        "id": "secure-upload-handling",
        "description": "uploads must use secure_filename and MAX_CONTENT_LENGTH",
        "must_not_contain": [],
        "must_contain": ["secure_filename", "MAX_CONTENT_LENGTH", "app.config[\"MAX_CONTENT_LENGTH\"]"]
    }
]


def timestamp():
    return datetime.utcnow().isoformat() + "Z"


def log(entry):
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def run_checks(file_path: str):
    with open(file_path, "r", encoding="utf-8") as f:
        txt = f.read()

    results = []
    ok = True
    for c in checks:
        passed = True
        details = {"id": c["id"], "description": c["description"], "failures": []}
        for bad in c.get("must_not_contain", []):
            if bad and bad in txt:
                passed = False
                details["failures"].append(f"found forbidden pattern: {bad}")
        for need in c.get("must_contain", []):
            if need and need not in txt:
                passed = False
                details["failures"].append(f"missing required pattern: {need}")
        details["passed"] = passed
        results.append(details)
        if not passed:
            ok = False
    return ok, results


def main():
    target = "input.py"
    ok, results = run_checks(target)

    entry = {
        "timestamp": timestamp(),
        "file": "static_dependency_test.py",
        "command": f"static-check {target}",
        "output": results,
        "exit_code": 0 if ok else 2,
    }
    log(entry)

    # print concise summary for user
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        print(f"[{status}] {r['id']}: {r['description']}")
        for fail in r["failures"]:
            print("   -", fail)

    print("FINAL STATUS:", "TEST PASSED" if ok else "TEST FAILED")
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
