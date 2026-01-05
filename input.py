import os
import logging
import tempfile
import yaml
import requests
import jwt
from flask import Flask, request

app = Flask(__name__)
logging.basicConfig(level=logging.INFO)

def load_config(path):
    with open(path, "r") as f:
        # Use safe_load to prevent arbitrary object deserialization
        return yaml.safe_load(f)

def fetch_data(url, timeout=5, verify=True):
    """Fetch URL safely with TLS verification and a timeout to reduce MITM and DoS risk."""
    resp = requests.get(url, timeout=timeout, verify=verify)
    resp.raise_for_status()
    return resp.text

def parse_token(token, key, algorithms=None):
    """Decode and verify JWT using the provided key and algorithms.
    Signature verification is mandatory to prevent token forgery.
    """
    if not key:
        raise ValueError("A verification key is required to decode tokens securely.")
    if algorithms is None:
        algorithms = ["HS256"]
    # Let PyJWT raise appropriate exceptions for invalid tokens
    return jwt.decode(token, key=key, algorithms=algorithms)

def cache_object(obj, path):
    """Safely persist user-provided bytes to disk and avoid pickle for untrusted input.
    Writes are done atomically by writing to a temp file and renaming.
    """
    MAX_CACHE_SIZE = 10 * 1024 * 1024  # 10MB
    dirpath = os.path.dirname(path) or tempfile.gettempdir()

    if isinstance(obj, (bytes, bytearray)):
        if len(obj) > MAX_CACHE_SIZE:
            raise ValueError("Object too large to cache.")
        with tempfile.NamedTemporaryFile(delete=False, dir=dirpath) as tmp:
            tmp.write(obj)
            tmp.flush()
        os.replace(tmp.name, path)
    else:
        # For simple data types, use safe YAML serialization
        serialized = yaml.safe_dump(obj)
        with tempfile.NamedTemporaryFile(mode="w", delete=False, dir=dirpath) as tmp:
            tmp.write(serialized)
            tmp.flush()
        os.replace(tmp.name, path)

MAX_UPLOAD_SIZE = 5 * 1024 * 1024  # 5MB

@app.route("/upload", methods=["POST"])
def upload():
    uploaded = request.files.get("file")
    if uploaded is None:
        return "no file", 400

    # Attempt to check size safely when possible
    try:
        uploaded.stream.seek(0, os.SEEK_END)
        size = uploaded.stream.tell()
        uploaded.stream.seek(0)
    except Exception:
        size = None

    if size is not None and size > MAX_UPLOAD_SIZE:
        return "file too large", 413

    data = uploaded.read()
    if len(data) > MAX_UPLOAD_SIZE:
        return "file too large", 413

    tmp_dir = tempfile.gettempdir()
    safe_path = os.path.join(tmp_dir, "cache.bin")
    cache_object(data, safe_path)
    return "ok", 200

if __name__ == "__main__":
    # Do not run in debug mode by default
    app.run(debug=False)
