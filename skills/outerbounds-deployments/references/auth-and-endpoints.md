# Auth and calling endpoints

## Choosing `auth.type`

| `auth.type` | Who can reach it | URL (per the Outerbounds docs) |
| --- | --- | --- |
| `Browser` (default) | People signed in to Outerbounds, through SSO in a browser | `ui-…` |
| `API` | Programs sending `x-api-key: <Metaflow token>` | `api-…` |
| `BrowserAndApi` | Both: browser users on one URL, programs on the other | Two URLs: `ui-…` for the browser, `api-…` for code |

- **A Browser app can't be called from code.** A script gets the SSO login page instead of
  your JSON, and `DeployedApp.auth()` raises "Only API auth style is supported for
  accessing auth headers". If anything other than a person in a browser will call the app,
  use `API` or `BrowserAndApi`.
- **Spelling is exact:** `BrowserAndApi`. The docs' `BrowserAndAPI` is rejected.
- `--private-access` (`auth.public: false`) restricts access further; the default is
  public to the deployment's users.
- **Unverified:** the `ui-`/`api-` prefixes and the two URLs for `BrowserAndApi` come from
  the Outerbounds docs and the `url_slug` help text. The CLI prints the single URL the
  platform returns, and `outerbounds app info --name …` shows the external URL. These
  behaviours weren't checked against a live deployment.

## BrowserAndApi: one app, a UI and an API

Use this when people need a page (dashboard, tracking UI, playground) and code needs to
call the same app, for example MLflow, Evidently or a model playground.

- **One process, one port.** Both URLs reach the same server on `port`. There's no
  separate API port.
- **Split routes by path,** not by port. Put the browser pages at `/` and API routes under
  `/api/...`. Programs call `https://api-…/api/...` with `x-api-key`; people open
  `https://ui-…/`.
- **Pages call the API relative to their own origin** (`fetch("api/score")`). The browser
  is already authenticated on the `ui-` URL, so the page needs no token, and must never
  embed one.
- **Programs never use the `ui-` URL.** It needs SSO.
- **Health checks and readiness** don't depend on auth type. Keep a cheap route such as
  `/api/health`.

```yaml
name: my-scorer
port: 8000
commands:
  - uvicorn main:app --host 0.0.0.0 --port 8000
auth:
  type: BrowserAndApi
dependencies:
  python: "3.12"
  from_requirements_file: requirements.txt
```

The full working app is in examples/ui-and-api/: an HTML page at `/`, JSON at
`/api/score`, and a client.

Messages from the CLI say "App" for Browser auth and "Endpoint" for `API` or
`BrowserAndApi`.

## Calling an API endpoint

The header is `x-api-key`, and its value is the caller's Metaflow token. Metaflow already
builds the right headers in `metaflow.metaflow_config.SERVICE_HEADERS`:

| Where the code runs | Where the token comes from | Works with `SERVICE_HEADERS`? |
| --- | --- | --- |
| Laptop or workstation after `outerbounds configure` | `~/.metaflowconfig/config.json` | Yes |
| Metaflow task with `--with kubernetes` | `METAFLOW_SERVICE_HEADERS` env var, set by Metaflow | Yes |
| Argo Workflows (scheduled flows) | Same env var, written into the workflow at `argo-workflows create` time, so it carries the **deployer's** token | Yes |
| Anywhere without either | Nothing | No: the dict is empty. Fail clearly. |

<!-- verify-same-as: examples/fastapi-endpoint/client.py -->
```python
def auth_headers():
    from metaflow.metaflow_config import SERVICE_HEADERS

    if "x-api-key" not in SERVICE_HEADERS:
        raise SystemExit("No Outerbounds token found. Run `outerbounds configure` first.")
    return dict(SERVICE_HEADERS)
```

- The client needs `pip install outerbounds` (it brings Metaflow).
- Pass `dict(SERVICE_HEADERS)`, a copy; don't mutate Metaflow's global dict.
- A common older snippet reads only `init_config()["METAFLOW_SERVICE_AUTH_KEY"]`. That fails
  inside Kubernetes and Argo tasks, which have no config file. Its fallback,
  `json.loads(os.environ["METAFLOW_SERVICE_HEADERS"])`, also needs `import json`.
  `SERVICE_HEADERS` covers both cases.
- Never paste the token into code, configs or logs.

### From a Metaflow flow

Find the URL by deployment name with `AppDeployer.list_deployments` (a classmethod), then
call it with `SERVICE_HEADERS`. The step works locally and with `--with kubernetes`:

<!-- verify-same-as: examples/call-from-flow/flow.py -->
```python
def lookup_url(name):
    from metaflow.apps import AppDeployer

    apps = AppDeployer.list_deployments(name=name)
    if not apps:
        raise RuntimeError(f"No deployment named {name!r}")
    return apps[0].public_url
```

- `DeployedApp.auth()` returns the same headers for API apps.
- `DeployedApp.internal_url` is an in-cluster `http://` URL that, per its docstring, needs
  no auth headers from inside the cluster. **Unverified.**

### OpenAI-compatible servers (vLLM)

```python
from openai import OpenAI
client = OpenAI(base_url=url.rstrip("/") + "/v1", api_key="unused", default_headers=auth_headers())
```

### WebSockets

Use `wss://` with the host from the deployment URL, and pass the same headers
(`websockets.connect(ws_url, additional_headers=auth_headers())`). For long-lived
connections use `replicas.fixed`, since request-rate autoscaling is the wrong signal.

## Testing a client without deploying

Run the app locally (`uvicorn main:app --host 0.0.0.0 --port 8000`) and point the client
at `http://127.0.0.1:8000`. To exercise the header path, set
`METAFLOW_SERVICE_HEADERS='{"x-api-key": "test"}'` in the client's environment; this is
exactly what a Kubernetes task sees.
