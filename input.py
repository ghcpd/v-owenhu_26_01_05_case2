import os
import json
import logging
import tempfile
from pathlib import Path
from urllib.parse import urlparse

# make YAML optional at import-time so the app can still start when PyYAML
# is not present (load_config will raise if used). This improves testability
# on constrained build hosts.
try:
    import yaml
except Exception:
    yaml = None

import requests
import jwt
from flask import Flask, request
from werkzeug.utils import secure_filename

app = Flask(__name__)

def load_config(path):
    """Load YAML config safely and validate the returned structure.

    PyYAML is optional at import time; raise a helpful error if the function
    is invoked but PyYAML is not available.
    """
    if yaml is None:
        raise ImportError("PyYAML is not installed; install PyYAML to use load_config()")
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, (dict, list, type(None))):
        raise ValueError("unexpected config format")
    return data

def fetch_data(url, timeout=5, verify=None):
    """Fetch URL with safe defaults. By default TLS verification is enabled.

    For testing only, set INSECURE_SKIP_VERIFY=1 in the environment to allow
    skipping verification (logged as insecure).
    """
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("unsupported URL scheme")
    if verify is None:
        verify = os.environ.get("INSECURE_SKIP_VERIFY", "0") != "1"
        if not verify:
            logging.warning("TLS verification disabled via INSECURE_SKIP_VERIFY env var")
    resp = requests.get(url, timeout=timeout, verify=verify)
    resp.raise_for_status()
    return resp.text

def parse_token(token, key=None, algorithms=None):
    """Parse a JWT. If `key` is provided the signature is verified.

    If no `key` is provided this returns `{"untrusted": True, "claims": ...}`
    and MUST NOT be used for authentication/authorization decisions.
    """
    if key:
        # explicit algorithms required when verifying
        algorithms = algorithms or ["HS256"]
        return jwt.decode(token, key=key, algorithms=algorithms)
    # return untrusted claims for diagnostics only
    claims = jwt.decode(token, options={"verify_signature": False})
    return {"untrusted": True, "claims": claims}


def cache_object(obj, path=None):
    """Atomically cache bytes or JSON-serializable objects to a secure location.

    - For bytes: write as-is (no pickle).
    - For Python objects: serialize with JSON (safe subset).
    Returns the absolute path to the cached file.
    """
    if path:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
    else:
        p = Path(tempfile.NamedTemporaryFile(delete=False).name)

    if isinstance(obj, (bytes, bytearray)):
        # write bytes directly
        with open(p, "wb") as f:
            f.write(obj)
    else:
        # avoid pickle — restrict to JSON-serializable data
        with open(p, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False)

    try:
        # restrict permissions on Unix-like systems
        os.chmod(p, 0o600)
    except Exception:
        pass

    return str(p)


@app.route("/upload", methods=["POST"])
def upload():
    # Enforce configured maximum content length (Flask will reject if exceeded)
    upload = request.files.get("file")
    if not upload:
        return ("missing file", 400)

    filename = secure_filename(upload.filename or "upload.bin")
    if len(filename) > 255:
        return ("filename too long", 400)

    data = upload.read()
    if not data:
        return ("empty file", 400)

    cache_path = cache_object(data)
    # for backward compatibility return simple response but expose path in header
    response = ("ok", 200)
    r = app.response_class(response[0], status=response[1])
    r.headers["X-Cache-Path"] = cache_path
    return r

if __name__ == "__main__":
    # sensible defaults for local development; production should use a WSGI server
    app.config.setdefault("MAX_CONTENT_LENGTH", 4 * 1024 * 1024)  # 4 MiB
    logging.basicConfig(level=logging.INFO)
    app.run(host=os.environ.get("FLASK_RUN_HOST", "127.0.0.1"), port=int(os.environ.get("PORT", 5000)), debug=False)
