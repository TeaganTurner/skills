"""One app that serves a browser UI and a programmatic API (auth type BrowserAndApi).

Browser users open the UI URL and sign in through Outerbounds SSO. Scripts call the API
URL with an `x-api-key` header. Both URLs reach this same process and port, so keep
API routes under /api/ and page routes elsewhere.

Run locally: uvicorn main:app --host 0.0.0.0 --port 8000
"""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

app = FastAPI()

PAGE = """<!doctype html>
<html><body>
<h1>Scorer</h1>
<input id="t" value="this is good"><button onclick="go()">Score</button>
<pre id="out"></pre>
<script>
async function go() {
  // Relative URL: the page calls the API on the same origin it was served from.
  const r = await fetch("api/score", {method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({text: document.getElementById("t").value})});
  document.getElementById("out").textContent = JSON.stringify(await r.json());
}
</script>
</body></html>"""


class ScoreRequest(BaseModel):
    text: str


@app.get("/", response_class=HTMLResponse)
def page():
    return PAGE


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/score")
def score(req: ScoreRequest):
    return {"score": round(min(1.0, len(req.text) / 100), 3)}
