"""Call an API-auth deployment from a Metaflow step.

Works locally and remotely (`--with kubernetes`, Argo Workflows): Metaflow's
SERVICE_HEADERS reads the token from your config on a laptop and from
METAFLOW_SERVICE_HEADERS inside remote tasks.

    python flow.py run --app my-endpoint      # look the URL up by deployment name
    python flow.py run --url https://api-...   # or pass the URL explicitly
"""
from metaflow import FlowSpec, Parameter, step


def lookup_url(name):
    from metaflow.apps import AppDeployer

    apps = AppDeployer.list_deployments(name=name)
    if not apps:
        raise RuntimeError(f"No deployment named {name!r}")
    return apps[0].public_url


class ScoreWithEndpointFlow(FlowSpec):
    app = Parameter("app", default="my-endpoint", help="deployment name to look up")
    url = Parameter("url", default="", help="explicit deployment URL (skips the lookup)")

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

    @step
    def end(self):
        print("result:", self.result)


if __name__ == "__main__":
    ScoreWithEndpointFlow()
