"""Flask API deployed with CLI flags only (no config file).

Run locally: python app.py --host 0.0.0.0 --port 8000
"""
import argparse
import os

from flask import Flask

app = Flask(__name__)


@app.route("/")
def hello():
    return {"message": os.environ.get("GREETING", "hello")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    app.run(host=args.host, port=args.port)
