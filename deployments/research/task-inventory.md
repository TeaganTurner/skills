# Task inventory: `outerbounds-deployments`

Phase 1 output, 2026-12-01. **Status: awaiting user review (Phase 1 stop).**

**Columns:**
- **Pri:** P1 = must be in `SKILL.md`; P2 = in `SKILL.md` briefly, depth in references;
  P3 = reference only.
- **Scope:** D = in-depth topic (D04); C = a D11 candidate, pending your decision;
  B = brief reference.
- **Pitfalls:** see `notes/pitfalls.md`.
- **Eval:** ✔ silent-failure candidate (the mistake still validates or deploys);
  ○ loud-failure or knowledge task; – no eval.
- **Check:** the automated check that could catch it (D06/D14): `cfg` = config validates;
  `cmd` = deploy argv parses and merges; `serve` = local serve and probe; `auth` = client
  against the mock endpoint; `pkg` = package contents; `sec` = no plaintext secrets;
  `judge` = rubric only.

| # | User-phrased task | Pri | Scope | Pitfalls | Evidence | Eval | Check |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T01 | "Deploy my FastAPI/Flask app to Outerbounds" (app + config + command) | P1 | D | P05, P06, P09, P35, P36 | IE/t0, IE/t4; cgt §1-§2 | ✔ | cfg, cmd, serve |
| T02 | "Turn this long deploy command into a config file" / "override one value for a test" | P1 | D | P07, P23, P24, P25 | cgt §4-§5; V23-V30 | ✔ | cfg, cmd |
| T03 | "Run a setup step (download model) before starting the server" | P1 | D | P07, P08, P10 | DD "Multi-Step"; IE/t3; cgt §6 | ✔ | cfg, judge |
| T04 | "Make my endpoint callable from a Python script" | P1 | D | P14, P15, P16 | IE/README; cgt §11 | ✔ | cfg, auth |
| T05 | "Call my deployment from a Metaflow step running on Kubernetes/Argo" | P1 | D | P15, P16 | cgt §11; IE/t6, IE/t7, IE/t9 | ✔ | auth (env-only mode) |
| T06 | "Use my HF / OpenAI key in the app without committing it" | P1 | D | P11 | DD "Using Secrets"; cgt §9 | ✔ | sec, cfg |
| T07 | "Pass config values via env vars" (flags, model name) | P2 | D | P12 | V31, V32 | ✔ | cfg, judge |
| T08 | "Give it 4 CPUs, 16 GB RAM, 100 GB disk, a GPU" | P1 | D | P17, P18 | V05, V06 | ✔ | cfg |
| T09 | "Autoscale between 1 and 5 on traffic" / "scale to zero when idle" | P1 | D | P19, P20, P21 | V12-V16; DD "Scaling" | ✔ | cfg |
| T10 | "Keep exactly N workers (WebSocket / strict SLA)" | P2 | D | P20, P21 | IE/t9; DD | ○ | cfg |
| T11 | "Serve an LLM with vLLM on a GPU pool" | P2 | D (+B recipe) | P22, P23, P26, P34 | IE/t2, IE/t3, IE/t9 | ✔ | cfg, judge |
| T12 | "Install my requirements" / "pin the Python version" | P1 | D | P27, P28, P29, P30 | cgt §8 | ✔ | cfg, judge |
| T13 | "Use my own Docker image (and don't install anything on top)" | P1 | D | P26 | cgt §8; IE/t6, IE/t9 | ✔ | cfg |
| T14 | "Ship my model file / SQL / start script / Streamlit theme too" | P1 | D | P02, P03, P04, P30 | V35-V37 | ✔ | pkg, cfg |
| T15 | "Deploy a prebuilt container with no code (agent, sidecar)" | P3 | D | — | IE/t6; cgt §7 | ○ | cmd |
| T16 | "Show my Metaflow run results in a dashboard app" | P2 | D | P15 | IE/t1 metaflow_access; cgt §9 [I] | ○ | serve, judge |
| T17 | "Redeploy after a code change" / "a deploy is stuck in progress" | P2 | D | P33 | cgt §10 | ○ | judge |
| T18 | "List / delete my deployment" | P2 | D | P32 | cgt §10 | ✔ | judge (`delete` scoped by project/branch or `--id`) |
| T19 | "My deploy times out / never becomes ready" (troubleshooting) | P2 | D | P05, P06, P34 | IE/t9; cgt §10 | ○ | judge |
| T20 | "Serve both a UI and an API from one app" | P2 | C | P13 | DD; V04 | ○ | cfg |
| T21 | "Give my app a stable, readable URL" | P3 | C | P31 | DD "Managing URLs"; V19, V20 | ○ | cfg |
| T22 | "Give my app a Postgres database" | P3 | C | P37 | DD; IE/t7; cgt §13 | ✔ | cfg |
| T23 | "Run my app under a project/branch" | P3 | C | P38 | cgt §10 | ○ | cmd, judge |
| T24 | "Let my app use a different AWS role" | P3 | C | — | DD "cloud access" [I only] | – | — |
| T25 | "Deploy an app from inside a flow / find its URL from code" (AppDeployer, `@app_deploy`) | P3 | B | — | cgt §12; IE/t6, IE/t7 | – | — |
| T26 | Framework recipes: Streamlit, FastAPI with gunicorn/uvicorn, OpenWebUI | P3 | B | P06 | IE/t1, IE/t4 | – | — |
| T27 | Observability: Evidently, Datadog agent, MLflow | P3 | B | — | IE/t5, IE/t6, IE/t7 | – | — |

## Proposed eval themes (about 10 silent-failure tasks; finalized in Phase 4)

Each theme names its target pitfall and a trap a baseline agent is likely to write:

1. **T14 / P02, P03:** "the app reads `model.pkl` and `queries/*.sql`"; trap
   `suffixes: [.pkl, .sql]` drops the `.py` files. Check: `pkg`.
2. **T04 / P14:** "teammates call it from a script"; trap: Browser auth is left as the
   default. Check: `cfg`.
3. **T05 / P15:** "a flow step on Kubernetes calls the endpoint"; trap: the client reads
   only `~/.metaflowconfig`. Check: `auth` with env-only mode.
4. **T06 / P11:** "use the HF token stored in integration `hf-token`"; trap: the token goes
   in `environment`. Check: `sec`, `cfg`.
5. **T09 / P20, P21:** "at least 2 workers, burst to 6"; trap: `min: 2` alone, or `fixed`.
   Check: `cfg`.
6. **T08 / P18:** "100 GB disk"; trap: `disk: 100`. Check: `cfg` (resolved value).
7. **T03 / P08, P10:** "download the weights, then serve"; trap: a quoted `&&` after `--`,
   or the server not last. Check: `cmd`, judge.
8. **T13 / P26:** "vLLM image, plus a client `requirements.txt` in the folder"; trap: no
   `no_deps`. Check: `cfg`.
9. **T01 / P05, P06:** "Streamlit dashboard"; trap: port 8000 vs 8501, or a localhost
   bind. Check: `serve`.
10. **T02 / P01, P24, P29:** "convert this command (with tags, pools, pypi) to a config";
    traps: string tags, `src_path`, `--pypi`, comma pools. Check: `cfg`, `cmd`.

**Negatives (should not trigger):** a Kubernetes Deployment manifest; a Vercel/Netlify
deploy; Docker Compose; Metaflow `argo-workflows create` / `@schedule`.

**Held-out candidates (3):** T12/P28+P30 (pin python, deploy from another dir); T22/P37
(postgres); T18/P32 (delete one app safely).

## Decisions needed at this stop

1. **D11 candidates T20-T24:** include in depth, brief, or drop? T24 has no code evidence,
   only the deep-dive docs.
2. **T25 (AppDeployer / `@app_deploy`):** brief reference, or in depth? It is the main way
   flows find app URLs (IE/t6, IE/t7, IE/t9).
3. **Live spot-checks (plan Task 17):** the "Not verifiable offline" list in
   `notes/verify-log.md`, in particular what the platform injects into the container
   (T16) and the `ui-`/`api-` URLs.
