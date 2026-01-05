import os
import platform
import subprocess
import sys
import datetime
import json

LOG_PATH = os.path.join("logs", "test_run.log")

os.makedirs("logs", exist_ok=True)

def log_entry(module_file, cmd, output, exit_code):
    entry = {
        "timestamp": datetime.datetime.utcnow().isoformat() + "Z",
        "file": module_file,
        "command": cmd,
        "output": output,
        "exit_code": exit_code,
    }
    with open(LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

def run_command(cmd, shell=False):
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=shell, text=True)
    out, _ = proc.communicate()
    return proc.returncode, out

# Setup environment
system = platform.system()
print(f"Detected platform: {system}")
if system in ("Linux", "Darwin"):
    # run setup script if present
    if os.path.exists("./setup.sh"):
        print("Running setup.sh to prepare environment...")
        code, out = run_command(["bash", "./setup.sh"])  # shell False
        log_entry("setup.sh", "bash ./setup.sh", out, code)
        print(out)
else:
    # Windows: use pip install
    print("Installing requirements with pip (Windows)...")
    code, out = run_command([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"] )
    log_entry("pip install -r requirements.txt", "pip install -r requirements.txt", out, code)
    print(out)

# Define the per-module test runner code
CHECKER = r'''
import importlib.util, sys, inspect, tempfile, os
from types import ModuleType
errors = []

path = sys.argv[1]
name = os.path.splitext(os.path.basename(path))[0]
spec = importlib.util.spec_from_file_location(name, path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
src = inspect.getsource(mod)

# YAML check
if 'yaml.safe_load' not in src:
    errors.append('YAML: missing safe_load')

# Requests TLS verification check
if 'verify=False' in src:
    errors.append('requests: verify=False used')

# JWT signature check
if 'verify_signature' in src and 'False' in src:
    errors.append('jwt: signature verification disabled')

# Pickle usage check
if 'pickle.dump' in src or 'pickle.load' in src:
    errors.append('pickle: serialization of untrusted data')

# parse_token signature check
if hasattr(mod, 'parse_token'):
    sig = inspect.signature(mod.parse_token)
    if 'key' not in sig.parameters:
        errors.append('parse_token: missing key parameter')
else:
    errors.append('parse_token: missing')

# cache_object atomicity check
if 'NamedTemporaryFile' not in src or 'os.replace' not in src:
    errors.append('cache_object: should use atomic write (NamedTemporaryFile + os.replace)')

# upload size check
if 'MAX_UPLOAD_SIZE' not in src and 'file too large' not in src:
    errors.append('upload: no upload size limit detected')

# Dynamic tests (only if not failing so far)
if not errors:
    # test cache_object
    tmp = tempfile.NamedTemporaryFile(delete=False)
    tmp.close()
    try:
        if hasattr(mod, 'cache_object'):
            mod.cache_object(b'abc', tmp.name)
            with open(tmp.name, 'rb') as fh:
                d = fh.read()
            if d != b'abc':
                errors.append('cache_object: wrote unexpected content')
        else:
            errors.append('cache_object: missing')
    finally:
        try:
            os.remove(tmp.name)
        except Exception:
            pass

    # test parse_token: attempt to encode and decode a token using PyJWT
    import jwt
    payload = {'user': 'alice'}
    secret = 'test-secret'
    token = jwt.encode(payload, secret, algorithm='HS256')
    try:
        # secure parse_token should require a key and succeed
        res = mod.parse_token(token, key=secret, algorithms=['HS256'])
        if isinstance(res, dict) and res.get('user') == 'alice':
            pass
        else:
            errors.append('parse_token: did not return expected payload')
    except TypeError as e:
        errors.append('parse_token: signature verification not implemented or wrong signature')
    except Exception as e:
        errors.append('parse_token: raised unexpected exception: ' + str(e))

# Output
if errors:
    print('\n'.join(errors))
    sys.exit(2)
else:
    print('OK')
    sys.exit(0)
'''

modules = ["input_backup.py", "input.py"]

for m in modules:
    cmd = [sys.executable, "-c", CHECKER, m]
    print(f"Running security checks against {m}...")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out, _ = proc.communicate()
    code = proc.returncode
    # write a human readable log entry and structured log
    print(out)
    status_line = "TEST PASSED" if code == 0 else "TEST FAILED"
    print(status_line)
    # Structured logging
    log_entry(m, ' '.join(cmd), out + '\n' + status_line, code)

# Determine overall exit code
final_code = 0
# We expect input.py (secure) to pass (exit code 0) and input_backup.py to likely fail
# If secure file failed, mark overall failure
for m in modules:
    with open(LOG_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            e = json.loads(line)
            if e['file'] == 'input.py' and e['exit_code'] != 0:
                final_code = 1

if final_code == 0:
    print('All secured tests passed')
else:
    print('Some secured tests failed')
sys.exit(final_code)
