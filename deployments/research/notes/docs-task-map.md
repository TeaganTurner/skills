# Docs task map: `outerbounds-deployments`

User-phrased tasks mapped to where the docs cover them. Phase 1 (Gather), 2026-12-01.
This file records what the **docs** say. Code ground truth and docs-vs-code conflicts are
in `code-ground-truth.md`. Claims checked by running them are in `verify-log.md`.

**Source abbreviations:**

| Abbrev | Path (under `deployments/sources/`) |
| --- | --- |
| `IE/README` | `inference-examples/README.md` @ `b653c45` |
| `IE/conf` | `inference-examples/configuration.md` |
| `IE/tN` | `inference-examples/tutorial-N-*/` |
| `CLI` | `Deployments CLI Reference Markdown` (docs page `inference-cli-reference`) |
| `DD` | `Deployments deep dive markdown` (docs page `inference-deep-dive`) |

## Tasks → sources

| # | User-phrased task | Docs coverage | Notes |
| --- | --- | --- | --- |
| 1 | "Deploy my Flask/FastAPI app to Outerbounds" | IE/README "Creating a Deployment"; IE/t0 `app/README.md`, `endpoint/README.md`; IE/t4 `config.yml` | `--name`, `--port`, then `--` and the local start command. The app binds `0.0.0.0` (IE/t0 `main.py:21`; IE/t4 gunicorn `--bind 0.0.0.0:8000`). |
| 2 | "Turn my deploy command into a config file" | IE/conf "Config File"; CLI tip, "Complete Example"; DD "Setup the Deployment config" | The config has `commands:` instead of `--`. The docs recommend config files. |
| 3 | "Override one setting from the CLI for a quick test" | DD tip (line 34); IE/t2 README `--env "MODEL_NAME=..."` on top of `--config-file` | Merge semantics aren't documented anywhere → code. |
| 4 | "Run a setup script before the server starts" (multi-step) | DD "Multi-Step Startups"; IE/t3 `app-conf.yaml` (download, then `vllm serve`); IE/t9 (pip install, then serve) | `commands` is a list run in order. IE/conf: "no CLI override… must live in config file". |
| 5 | "Make my endpoint callable from Python / a script" (API auth) | IE/README "Accessing your API endpoint"; IE/t0 `endpoint/README.md`, `client.py`; DD "API vs UI Access" | `--auth-type API`; header `x-api-key` = Metaflow token. |
| 6 | "Call my deployment from inside a Metaflow flow / Argo" | IE/README `auth()` (`METAFLOW_SERVICE_HEADERS` fallback); IE/t6 `traceflow.py`; IE/t7 `train_flow.py` | `AppDeployer().list_deployments(name=...)` gives the URL (`internal_url`, `public_url`) and `.auth()` (IE/t9 `client.py:103-113`). |
| 7 | "Serve both a UI and an API from one app" | DD "API vs UI Access" (`BrowserAndAPI`, two URLs `ui-`/`api-`); IE/t5 and IE/t7 use `BrowserAndApi` | **Spelling conflict** (D11): DD says `BrowserAndAPI`, the tutorials and schema say `BrowserAndApi`. |
| 8 | "Deploy a Streamlit dashboard" | IE/t1 `hello-world/` (port 8501, `streamlit run main.py`) | Browser auth (the default). |
| 9 | "Show Metaflow run results in a dashboard app" | IE/t1 `metaflow_access/` (`namespace(None)`, `Flow(...)`, requirements include `outerbounds`) | How the app gets Metaflow credentials isn't documented → code. |
| 10 | "Serve an LLM with vLLM on a GPU" | IE/t2 `app-config.yaml`; IE/t3; IE/t9 | `image: vllm/vllm-openai`, `gpu`, `compute_pools`, `secrets` (HF token), `--dtype=half`. |
| 11 | "Serve my fine-tuned model from S3" | IE/t3 `model_downloader.py` (metaflow `S3`), env vars for the paths | Large `shared_memory` and `disk`. |
| 12 | "Use my HF/OpenAI key without hard-coding it" | DD "Using Secrets"; CLI `--secret`; IE/t1 `openwebui/app-config.yaml`; IE/t6 | The secret is created as a UI integration; its keys become env vars (DD lines 61-65). |
| 13 | "Pass config values via env vars" | DD "Using Environment Variables"; CLI `--env`; IE/conf ("Complex values are JSON-ified") | |
| 14 | "Choose CPU/memory/GPU/disk" | CLI "Resources"; DD "Resource Management"; IE/conf | Defaults: cpu `1`, memory `4Gi`, disk `20Gi`. Units `Mi`/`Gi`. `shared_memory` only in CLI/DD/IE/t3. |
| 15 | "Autoscale, or scale to zero when idle" | CLI "Scaling Configuration"; DD "Scaling Workers" (`min: 0`) | `fixed` can't be combined with min/max (CLI line 129). rpm defaults to 60 (CLI, IE/conf). |
| 16 | "Keep a fixed number of workers" | DD "Using fixed number of workers"; IE/t5, IE/t7, IE/t9 (`fixed: 1`) | IE/t9: WebSocket sessions, so rpm is the wrong signal. |
| 17 | "Run on a specific GPU pool" | CLI `--compute-pools`; DD "Targeting compute pools" | **Prerequisite:** the pool needs "Inference deployments" enabled under Advanced Routing (DD line 195; IE/t6 README). Flag format conflict (D11). |
| 18 | "Install my dependencies" | DD "Dependency Management"; CLI "Dependencies"; IE/conf | A root `requirements.txt` is auto-used (DD line 207). Other sources: pyproject, `pypi`/`conda` dicts, `python`. |
| 19 | "Use my own Docker image" | CLI `--image`, `--no-deps`; DD; IE/t2, IE/t6, IE/t9 | `no_deps` "must be used with `--image`" (CLI line 259). IE/t9: baked deps shadow image packages. |
| 20 | "Ship non-Python files (SQL, YAML, model files)" | DD "Packaging non-python files"; CLI `--package-suffixes`, `--package-src-path` | "By default, we package all of your python files" (DD line 69). |
| 21 | "Deploy a prebuilt container with no code" | IE/t6 (`skip_code_package: true`, `no_deps: true`, image only) | `skip_code_package` isn't in CLI or DD. |
| 22 | "Update / redeploy my app" | IE/README ("run the same command over & over"); DD (deploy "modify an existing deployment with the same `name`") | `--force-upgrade` "if a deployment is currently being updated" (CLI). |
| 23 | "List / delete deployments" | IE/README; CLI `app list`, `app delete --name`; DD | Delete prompts for confirmation (IE/README). |
| 24 | "Give my app a stable URL" | CLI `--generate-static-url`; DD "Managing URLs" (`generate_static_url`, `url_slug`) | Static per project, branch and name in the perimeter. Exclusivity with `url_slug` → code (D11). |
| 25 | "Give my app a database" | DD "Connecting to your PostgreSQL database"; IE/t7 README; IE/t5, IE/t7 configs | `persistence: postgres` (DD misspells it `peristence`). `localhost:5432`, db/user `userspace_default`, password = `METAFLOW_SERVICE_AUTH_KEY`. |
| 26 | "Let my app access S3 / DynamoDB" | DD "Authenticating for cloud access" | Default perimeter task role. `OBP_AWS_DEPLOYMENT_IDENTITY` env overrides the role. |
| 27 | "My deploy times out / app never becomes ready" | IE/t9 README "Troubleshooting" | `--deployment-timeout`, `--readiness-condition async`, `outerbounds app logs --name … [--worker-id]`, `app info`. A 503 "no endpoints available" means the readiness probe failed. **Not in the CLI reference.** |
| 28 | "Find a deployment's URL from code" | IE/t6, IE/t7, IE/t9 (`metaflow.apps.AppDeployer`) | DD links a "Programmatic Deployer API" page that wasn't supplied. |
| 29 | "Tag / describe / categorize my deployment" | CLI `--tag`, `--description`, `--app-type` | Tag format conflict: CLI says `key:value` strings; IE/t2, IE/t5, IE/t7 use YAML dicts `- key: value`. |
| 30 | "Monitor logs/metrics" | DD "Monitoring"; IE/README "Outerbounds UI" | UI only, plus `app logs` (IE/t9). |

## Options that appear only in tutorials (not in CLI or DD)

- `skip_code_package` (IE/t6)
- `ephemeralStorage` under `resources` (IE/t2, IE/t4). Not in the schema field list → check
  whether it's rejected or silently ignored.
- `--deployment-timeout`, `--readiness-condition async`, `app logs`, `app info` (IE/t9)
- `package.src_path` (IE/t5, IE/t7; schema has `src_paths`)

## Defects and inconsistencies in the sources (examples are written fresh, D03)

| Source | Issue |
| --- | --- |
| IE/README, IE/t0 `endpoint/README.md` and `client.py` | `auth()` uses `json.loads` but `client.py` never imports `json` (NameError on the fallback path). |
| IE/t2 `scoring_client.py:11-19` | An unconditional `return` on line 13 makes the fallback code unreachable. |
| IE/t1 `metaflow_access/README.md` | "Development" runs `streamlit run main.py`, but the folder has `visualize.py` and deploys that. |
| IE/t3 `README.md` | Deploys `--config-file app-config.yaml`; the file is `app-conf.yaml`. |
| IE/t3 `app-conf.yaml` | `--cloud` relies on argparse prefix abbreviation of `--cloud_provider`. The `--task score` flag is used on an SFT LLM. |
| IE/t2 `app-config.yaml`, `mordern-bert-conf.yaml` | memory `"40G"` (decimal unit; the docs say `Mi`/`Gi`) and `ephemeralStorage`. Check against the validator. |
| IE/t0 `endpoint/requirements.txt` | Lists `torch` and `matplotlib` that a Flask hello-world doesn't need (slow image bake). |
| DD line 277 | `peristence: postgres` (typo). |
| IE/conf vs CLI | `--compute-pools` comma-separated vs repeatable; `--pypi name=version` vs `package==version`; deps "CLI override: No" vs documented flags; `src_path` vs `src_paths`. |
| CLI line 66 and DD line 112 | `BrowserAndAPI` vs `BrowserAndApi`. |

## Evidence of real-world pitfalls in the docs themselves

- **Prebuilt image + auto-detected `requirements.txt` breaks the image** (IE/t9 README,
  "ImportError: Error importing numpy"). The fix is `no_deps: true` and renaming client
  requirements.
- **A slow model load outruns the readiness timeout** (IE/t9).
- **Compute pool not enabled for inference** (DD line 195; IE/t6 prerequisites).
- **The KV cache doesn't fit:** a framework problem rather than an Outerbounds one. Brief
  mention only (IE/t9).
