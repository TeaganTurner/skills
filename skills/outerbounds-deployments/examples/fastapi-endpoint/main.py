"""Minimal JSON inference endpoint for an Outerbounds Deployment.

Rename `my-endpoint`, the routes and the model logic to what the user asked for.
Run locally: uvicorn main:app --host 0.0.0.0 --port 8000
"""
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()


class PredictRequest(BaseModel):
    text: str


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/predict")
def predict(req: PredictRequest):
    # Replace with real model inference (load the model once at import time, not per request).
    label = "positive" if "good" in req.text.lower() else "negative"
    return {"label": label}
