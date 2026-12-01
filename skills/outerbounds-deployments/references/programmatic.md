# Programmatic access: `AppDeployer` and `@app_deploy` (brief)

Most deployments should use `outerbounds app deploy` with a config file. Use the Python
API when code needs to **find** a deployment (its URL and auth headers), or, more rarely,
to deploy one from a flow.

## Find a deployment and call it (verified example)

The complete flow is examples/call-from-flow/flow.py. It was run locally against a mock
endpoint that requires `x-api-key`, using the same environment a Kubernetes task gets. The
`AppDeployer.list_deployments` and `DeployedApp.public_url` signatures were checked
against the pinned package. The lookup itself needs a live platform and wasn't run.

<!-- verify-same-as: examples/call-from-flow/flow.py -->
```python
    @step
    def start(self):
        import requests
        from metaflow.metaflow_config import SERVICE_HEADERS

        base = self.url or lookup_url(self.app)
        resp = requests.post(
            base.rstrip("/") + "/predict",
            json={"text": "this is good"},
            headers=dict(SERVICE_HEADERS),
            timeout=60,
        )
        resp.raise_for_status()
        self.result = resp.json()
        self.next(self.end)
```

`lookup_url` uses `AppDeployer.list_deployments(name=...)`, a classmethod that also
accepts `project`, `branch` and `tags=[{k: v}]`. It returns `DeployedApp` objects with:

| Attribute | What |
| --- | --- |
| `public_url` | External URL; call it with auth headers |
| `internal_url` | In-cluster `http://` URL (per its docstring, no auth headers needed from inside the cluster; unverified) |
| `auth()` | Auth headers (API and BrowserAndApi apps only) |
| `id`, `name`, `info()`, `logs()`, `scale_to_zero()`, `delete()` | Management |

## Deploying from Python (not covered in depth)

`AppDeployer(name=..., port=..., image=..., code_package=..., commands=[...], ...)`, then
`.deploy()`, returns a `DeployedApp`. Unlike the CLI, nothing is automatic:
- build the image yourself with `bake_image(...)`
- package code with `package_code(src_paths=[...])`
- `dependencies` and `package` keys don't exist here

`@app_deploy(cleanup_policy="none"|"scale_down"|"delete")` is a flow-level decorator that
exposes `current.apps` for deploying apps from steps. It doesn't set the app's
project/branch. Both are outside this skill's verified scope. Prefer the CLI unless the
user specifically needs deploys from inside a flow.
