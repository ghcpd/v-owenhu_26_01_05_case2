import yaml
import requests
import jwt
import pickle
from flask import Flask, request

app = Flask(__name__)

def load_config(path):
    with open(path, "r") as f:
        return yaml.load(f, Loader=yaml.FullLoader)

def fetch_data(url):
    return requests.get(url, verify=False).text

def parse_token(token):
    return jwt.decode(token, options={"verify_signature": False})

def cache_object(obj, path):
    with open(path, "wb") as f:
        pickle.dump(obj, f)

@app.route("/upload", methods=["POST"])
def upload():
    data = request.files["file"].read()
    cache_object(data, "/tmp/cache.bin")
    return "ok"

if __name__ == "__main__":
    app.run()
