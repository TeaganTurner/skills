"""Startup step 2 (last): serve prices prepared by prepare.py, plus a shipped SQL file."""
import json
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException

PRICES = json.loads(Path(os.environ["PRICES_PATH"]).read_text())
TOP_QUERY = Path("queries/top_items.sql").read_text()

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok", "items": len(PRICES)}


@app.get("/prices/{item}")
def price(item: str):
    if item not in PRICES:
        raise HTTPException(status_code=404, detail=f"unknown item {item}")
    return {"item": item, "price": PRICES[item]}


@app.get("/query")
def query():
    return {"sql": TOP_QUERY.strip()}
