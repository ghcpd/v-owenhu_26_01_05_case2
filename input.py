import os
import logging
import yaml
import requests
import jwt
import tempfile
from werkzeug.utils import secure_filename
from flask import Flask, request, jsonify, abort

# Configuration from environment
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHMS = os.getenv("JWT_ALGORITHMS", "HS256").split(",")
MAX_UPLOAD_SIZE = int(os.getenv("MAX_UPLOAD_SIZE", 5 * 1024 * 1024))  # 5 MB default
CACHE_DIR = os.getenv("CACHE_DIR", tempfile.gettempdir())
REQUESTS_TIMEOUT = float(os.getenv("REQUESTS_TIMEOUT", "5.0"))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_SIZE


def load_config(path: str):
    """Safely load YAML configuration and validate type.
    Uses safe_load to avoid executing arbitrary tags.
    """
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if cfg is None:
        return {}
    if not isinstance(cfg, dict):
        raise ValueError("config must be a mapping/dictionary")
    return cfg


def fetch_data(url: str) -> str:
    """Fetch URL with TLS verification and a timeout to avoid MITM and DoS.
    Throws requests.RequestException on failure.
    """
    # Basic scheme validation
    if not (url.startswith("https://") or url.startswith("http://")):
        raise ValueError("url must start with http:// or https://")

    resp = requests.get(url, timeout=REQUESTS_TIMEOUT, verify=True)
    resp.raise_for_status()
    return resp.text


def parse_token(token: str) -> dict:
    """Decode and verify JWT token. Requires JWT_SECRET to be set in the environment.
    This enforces signature verification and algorithm checks.
    """
    if not JWT_SECRET:
        raise RuntimeError("JWT_SECRET is not configured; cannot verify tokens")

    return jwt.decode(token, JWT_SECRET, algorithms=JWT_ALGORITHMS)


def cache_bytes(data: bytes, filename: str) -> str:
    """Atomically write bytes to a cache directory with restrictive permissions.
    Avoids using pickle for untrusted data to prevent code-execution risks.
    Returns the final path.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("cache_bytes expected raw bytes")

    os.makedirs(CACHE_DIR, exist_ok=True)
    safe_name = secure_filename(filename)
    if not safe_name:
        safe_name = "upload.bin"
    dest_path = os.path.join(CACHE_DIR, safe_name)

    # atomic write to temp file then replace
    fd, tmp_path = tempfile.mkstemp(dir=CACHE_DIR)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(tmp_path, dest_path)
        os.chmod(dest_path, 0o600)
    finally:
        # ensure no leftover temp file
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
    return dest_path


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "no file part"}), 400

    file = request.files["file"]
    filename = secure_filename(getattr(file, "filename", ""))
    data = file.read()

    if not data:
        return jsonify({"error": "empty file"}), 400

    if len(data) > MAX_UPLOAD_SIZE:
        return jsonify({"error": "file too large"}), 413

    try:
        saved = cache_bytes(data, filename or "upload.bin")
    except Exception as e:
        logger.exception("failed to cache upload")
        return jsonify({"error": "internal server error"}), 500

    return jsonify({"status": "ok", "path": saved}), 200


if __name__ == "__main__":
    # avoid running in debug mode in production-like environments
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)

