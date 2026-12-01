---
name: outerbounds-deployments
description: Create, configure, update and call Outerbounds Deployments, the long-running apps and inference endpoints (FastAPI, Flask, Streamlit, vLLM, any HTTP server) launched with `outerbounds app deploy` and a deployment config.yaml. Use when the user wants to deploy, serve or host an app or model endpoint on Outerbounds; write or fix an Outerbounds app config; choose auth (Browser, API, BrowserAndApi); call a deployed endpoint from a script or a Metaflow flow; set resources, GPUs, compute pools, replicas or autoscaling; attach secrets, environment variables, dependencies or extra files to a deployment; or debug a deployment that never becomes ready. Not for scheduling Metaflow flows (argo-workflows create, @schedule, @trigger), Kubernetes Deployment manifests, Docker Compose, or Vercel/Netlify/other hosting.
---

# Outerbounds Deployments

An Outerbounds **Deployment** is a long-running app or inference service behind a URL,
launched with `outerbounds app deploy`. Here it does not mean a Metaflow flow deployed to a
scheduler or a Kubernetes `Deployment`.

Checked against `outerbounds==0.12.56` (`ob-metaflow-extensions==1.6.37`). Names such as
`my-endpoint`, `gpu-pool` and `hf-token` are placeholders: rename them to what the user
asked for, and ask for real secret and compute-pool names if you don't know them.

## How a deploy works

`outerbounds app deploy`, run from the app folder:
1. validates the config (a YAML file, CLI flags, or both)
2. packages code from the current directory (only some file types; see rule 11)
3. bakes an image with your dependencies (Fast Bakery)
4. runs your `commands` in order as one bash script under `set -eEuo pipefail`
5. waits until the app answers on `port`, then prints the URL

Running the same command again with the same `name` updates the app in place.

## Minimal deployment

```
my-app/
  main.py            # FastAPI app object `app`
  requirements.txt   # fastapi, uvicorn
  config.yaml
```

<!-- verify-same-as: examples/fastapi-endpoint/config.yaml -->
```yaml
name: my-endpoint
port: 8000
description: Sentiment endpoint called from scripts and flows

# The server must listen on 0.0.0.0 and on exactly `port`.
commands:
  - uvicorn main:app --host 0.0.0.0 --port 8000

# Called from code, so API auth (the default, Browser, is SSO-only).
auth:
  type: API

dependencies:
  python: "3.12"
  from_requirements_file: requirements.txt

resources:
  cpu: "1"
  memory: "2Gi"

# Autoscale between 1 and 3 workers; add a worker per ~120 requests/minute.
replicas:
  min: 1
  max: 3
  scaling_policy:
    rpm: 120

tags:
  - team: ml
```

```bash
cd my-app
outerbounds app deploy --config-file config.yaml
```

The same app with CLI flags only. Everything after `--` is the app's own command:

```bash
outerbounds app deploy --name my-endpoint --port 8000 --auth-type API --python 3.12 -- uvicorn main:app --host 0.0.0.0 --port 8000
```

## Hard rules

1. **Bind `0.0.0.0` on exactly `port`.** Pass host and port explicitly in the start
   command (`uvicorn … --host 0.0.0.0 --port 8000`;
   `streamlit run app.py --server.address 0.0.0.0 --server.port 8501`; `vllm serve …
   --host 0.0.0.0 --port 8000`). A `127.0.0.1` bind or a different port deploys "fine",
   then times out waiting for readiness.
2. **Give the start command once:** either `commands:` in the config, or after `--` on the
   CLI, **never both** (that's an error). On the CLI, always put `--` before the app
   command; otherwise deploy swallows the app's flags (an app `--port 9000` becomes the
   deployment port).
3. **Multi-step startup goes in a `commands:` list, with the server last.** Steps run in
   order, a failing step or an unset `$VAR` stops startup, and the script is printed to the
   logs. On the CLI use `-- bash -c "step1 && step2"`. Never `-- "step1 && step2"`: that's
   one quoted token, which bash can't run.
4. **Prefer a config file.** CLI flags on top of `--config-file` override scalars
   (`--port`, `--cpu`), **append** to lists (`--tag`, `--secret`, `--compute-pools`), and
   merge `--env` key by key. Dependency settings and `commands` can't be set in both places.
5. **Unknown keys are silently ignored, so spell keys exactly:**
   - `auth.type` is `Browser`, `API` or `BrowserAndApi` (not `BrowserAndAPI`)
   - `package.src_paths` (plural) and `package.suffixes`
   - `persistence: postgres` (lowercase)
   - tags as a list of one-key dicts (`- team: ml`); on the CLI, `--tag team=ml`
   - `resources` has only `cpu`, `memory`, `gpu`, `disk` and `shared_memory`
     (`ephemeralStorage` is not a key)
6. **Units:**
   - memory, disk and shared memory are strings with binary units: `"512Mi"`, `"16Gi"`.
     Never `G`/`GB`, and never bare numbers: `disk: 100` means 100 MiB.
   - cpu: `"2"` or `"500m"`
   - gpu: a count such as `"1"`
   - `port` is an unquoted integer; `name` uses only lowercase letters, digits and `-`.
7. **Replicas:** either `fixed: N`, or `min` plus `max` (plus `scaling_policy.rpm`,
   default 60). Never combine them, and never give `max` without `min`. `min` alone means a
   fixed count. `min: 0` scales to zero, at the cost of a cold start on the first request.
   If nothing is set, you get 1 fixed worker.
8. **Auth by caller** (decision table below). The default, `Browser`, is SSO-only, so
   scripts and flows can't call it. Use `API` for programmatic callers, and `BrowserAndApi`
   when people use a UI and code calls an API on the same app.
9. **Calling an API endpoint:** send the header `x-api-key`. Read it from Metaflow's
   `SERVICE_HEADERS`, which works on a laptop (from `outerbounds configure`) and inside
   `@kubernetes` and Argo tasks (from `METAFLOW_SERVICE_HEADERS`):
   ```python
   from metaflow.metaflow_config import SERVICE_HEADERS
   requests.post(url + "/predict", json=payload, headers=dict(SERVICE_HEADERS), timeout=30)
   ```
   Never hard-code or print the token. Fail clearly when `"x-api-key"` is missing.
10. **Secrets:** create an integration in the Outerbounds UI and list it by name under
    `secrets:` (or `--secret NAME`). Its keys arrive as environment variables. Never put
    secret values in `environment`, `--env`, `commands` or committed files.
11. **Packaging:**
    - Only these file types ship by default: `.py .txt .yaml .yml .json .html .css .js .jsx
      .ts .tsx .md .rst`. They ship from the current directory, keeping relative paths.
    - Never shipped: hidden directories (`.streamlit/`). `.gitignore` isn't honoured.
    - `package.suffixes` **replaces** that list, so include `.py` (and `.txt` for
      `requirements.txt`) alongside new types such as `.csv`, `.sql`, `.pkl`, `.toml`.
    - Paths resolve from the directory you deploy from: `cd` into the app folder first.
    - In `src_paths` use `./` or an absolute path, never `.` (it mangles filenames).
12. **Dependencies: exactly one source.**
    - Sources: a top-level `requirements.txt` (auto-detected; a `pyproject.toml` wins if
      present), `from_requirements_file`, `from_pyproject_toml`, or a `pypi` or `conda`
      dict. There are no `--pypi`/`--conda` flags; the dicts go in the config file.
    - Pin `dependencies.python`; otherwise the image uses your local Python version.
    - With a prebuilt image (for example vLLM), set `no_deps: true` and keep
      `requirements.txt`/`pyproject.toml` out of the folder: packages baked on top shadow
      the image's own.
13. **Values:**
    - Quote environment values (`DEBUG: "true"`): an unquoted `true` arrives as `"True"`.
    - On the CLI, repeat `--compute-pools` for each pool; `--compute-pools a,b` creates one
      pool named `a,b`.
    - A GPU needs `resources.gpu` plus a compute pool with "Inference deployments" enabled.
14. **Destructive commands need the user's OK.**
    - `outerbounds app delete --name X` deletes **every** app named X in every
      project/branch. Scope it with `--project/--branch` or use `--id`, and don't add
      `--auto-approve` unless asked.
    - Don't `--force-upgrade` over someone else's in-progress rollout without asking.
    - Never run `outerbounds configure` with a token or print credentials.

## Decision tables

**Who calls the app → `auth.type`**

| Caller | `auth.type` | How they get in |
| --- | --- | --- |
| People in a browser only (Streamlit, dashboards) | `Browser` (default) | Outerbounds SSO |
| Code only (scripts, flows, other services) | `API` | `x-api-key` header |
| Both: a UI for people and an API for code | `BrowserAndApi` | Two URLs, one per access mode (see references/auth-and-endpoints.md) |

**Traffic → `replicas`**

| Situation | Config |
| --- | --- |
| Steady load, strict latency, long-lived connections (WebSockets) | `fixed: N` |
| Variable load | `min: 1`, `max: N`, `scaling_policy.rpm` |
| Rarely used, cost matters, cold starts OK | `min: 0`, `max: N` |

**Dependencies**

| Situation | Config |
| --- | --- |
| You have `requirements.txt` | `dependencies.from_requirements_file` (or leave it at the folder top), plus `python` |
| A few packages | `dependencies.pypi: {name: "1.2.3"}` (`""` means any version), plus `python` |
| Prebuilt image that already has everything | `image:` plus `no_deps: true`; install extras with the image's pip as a `commands` step |
| Image plus your packages on top | `image:` plus one dependency source |

**Config file vs flags:** use a config file for anything you'll redeploy or share. Use
flags for a one-off, or to override one value on top of a file (for example
`--env MODEL_NAME=...`).

## Commands

```bash
outerbounds app deploy --config-file config.yaml
outerbounds app deploy --config-file config.yaml --deployment-timeout 1800
outerbounds app deploy --config-file config.yaml --readiness-condition async
outerbounds app list
outerbounds app info --name my-endpoint
outerbounds app logs --name my-endpoint
outerbounds app delete --name my-endpoint --project my-project --branch main
```

- Raise `--deployment-timeout` (default 600) or use `--readiness-condition async` when the
  first start is slow, for example when downloading model weights.
- `app info` and `app logs` only find apps deployed with `--project/--branch` if you pass
  both flags again.

## When a deploy fails

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| "Workers are running. Waiting for … to be ready", then timeout | Wrong host/port bind, or a slow model load | Rule 1; raise `--deployment-timeout` |
| "Worker … is crashlooping", logs show ImportError / FileNotFoundError | Dependency missing or shadowed; file not packaged | Rules 11 and 12; `outerbounds app logs --name …` |
| A setting has no effect | Misspelled or unknown key, silently ignored | Rule 5; check against references/cli-and-config.md |
| "CLI Overrides are not allowed for the following fields: commands" | Command given both after `--` and in `commands:` | Rule 2 |
| "is currently being upgraded" | Another rollout in progress | Wait, or `--force-upgrade` with the user's OK |
| HTTP 401/403 or an SSO login page from a script | Browser auth, or a missing `x-api-key` | Rules 8 and 9 |

More symptoms and fixes are in references/troubleshooting.md.

## References: read when…

| File | Read when |
| --- | --- |
| [references/cli-and-config.md](references/cli-and-config.md) | Writing or checking any config key or CLI flag; merge rules; list, info, logs, delete, suspend; redeploys |
| [references/auth-and-endpoints.md](references/auth-and-endpoints.md) | Choosing auth; BrowserAndApi apps; calling an endpoint from scripts, flows, Kubernetes or Argo; WebSockets; OpenAI clients |
| [references/resources-and-scaling.md](references/resources-and-scaling.md) | CPU, memory, GPU, disk, shared memory, compute pools, replicas and autoscaling |
| [references/dependencies-and-packaging.md](references/dependencies-and-packaging.md) | requirements, pyproject, pypi/conda dicts, Python version, custom images, `no_deps`, which files ship |
| [references/secrets-env-metaflow.md](references/secrets-env-metaflow.md) | Secrets, environment variables, reading Metaflow artifacts from inside an app |
| [references/urls-persistence-projects.md](references/urls-persistence-projects.md) | Stable URLs (`generate_static_url`, `url_slug`), a Postgres database, project/branch |
| [references/programmatic.md](references/programmatic.md) | Finding or deploying apps from Python or a flow (`AppDeployer`, `@app_deploy`) |
| [references/troubleshooting.md](references/troubleshooting.md) | Readiness timeouts, crash loops, 503s, logs |
| [references/recipes.md](references/recipes.md) | Framework-specific start commands (FastAPI, Flask, Streamlit, vLLM, OpenWebUI) and observability apps |

## Examples

Each folder deploys as-is from inside it. Every config and deploy command here has been
validated against the pinned package.

| Folder | Shows |
| --- | --- |
| [examples/fastapi-endpoint/](examples/fastapi-endpoint/) | API endpoint, autoscaling, `requirements.txt`, Python client |
| [examples/streamlit-dashboard/](examples/streamlit-dashboard/) | Browser-auth dashboard, `pypi` dict, scale to zero |
| [examples/cli-flask/](examples/cli-flask/) | Flags only, no config file; `--` with the app's own flags |
| [examples/multi-step-with-data/](examples/multi-step-with-data/) | Prepare step then server; shipping `.csv`/`.sql` with `package.suffixes` |
| [examples/ui-and-api/](examples/ui-and-api/) | `BrowserAndApi`: browser UI plus API on one app |
| [examples/vllm-gpu/](examples/vllm-gpu/) | vLLM on a GPU pool, prebuilt image with `no_deps`, secret, OpenAI-style client |
| [examples/call-from-flow/](examples/call-from-flow/) | Calling an endpoint from a Metaflow step; finding its URL by name |
