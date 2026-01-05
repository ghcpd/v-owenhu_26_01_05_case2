import yaml
import requests
import jwt
import json
import logging
from flask import Flask, request
from typing import Any, Dict

app = Flask(__name__)
logger = logging.getLogger(__name__)

# Configuration
SECRET_KEY = "your-secret-key-here"  # Should be set via environment variable in production
REQUEST_TIMEOUT = 10  # seconds

def load_config(path: str) -> Dict[str, Any]:
    """Safely load YAML configuration file using SafeLoader."""
    try:
        with open(path, "r") as f:
            return yaml.load(f, Loader=yaml.SafeLoader)
    except yaml.YAMLError as e:
        logger.error(f"Failed to load YAML config: {e}")
        raise

def fetch_data(url: str) -> str:
    """Fetch data from URL with SSL verification enabled."""
    try:
        # verify=True is the default and ensures SSL certificate validation
        response = requests.get(url, verify=True, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()
        return response.text
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch data from {url}: {e}")
        raise

def parse_token(token: str) -> Dict[str, Any]:
    """Safely parse and verify JWT token with signature validation enabled."""
    try:
        # Signature verification is enabled - secret key must be provided
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.InvalidTokenError as e:
        logger.error(f"Invalid JWT token: {e}")
        raise

def cache_object(obj: Any, path: str) -> None:
    """Safely cache objects using JSON instead of pickle for untrusted data."""
    try:
        # Use JSON for safer serialization when possible
        if isinstance(obj, (dict, list, str, int, float, bool)):
            with open(path, "w") as f:
                json.dump(obj, f)
        else:
            # For non-JSON serializable objects, use pickle only for trusted data
            logger.warning(f"Using pickle for non-JSON-serializable object to {path}")
            with open(path, "wb") as f:
                pickle.dump(obj, f)
    except (json.JSONDecodeError, pickle.PicklingError) as e:
        logger.error(f"Failed to cache object: {e}")
        raise

@app.route("/upload", methods=["POST"])
def upload():
    """Handle file upload with proper error handling."""
    try:
        if "file" not in request.files:
            logger.warning("Upload request missing 'file' field")
            return "Error: No file provided", 400
        
        file = request.files["file"]
        if file.filename == "":
            logger.warning("Upload request with empty filename")
            return "Error: No file selected", 400
        
        data = file.read()
        cache_object(data, "/tmp/cache.bin")
        logger.info("File uploaded successfully")
        return "ok", 200
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        return "Error: Upload failed", 500

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run()
