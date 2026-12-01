"""Call the API side of a BrowserAndApi deployment.

Use the API URL (per the Outerbounds docs it starts with `api-`), not the browser `ui-`
URL. Needs `pip install outerbounds requests` and `outerbounds configure`, or a Metaflow
task on Kubernetes/Argo.

Usage: python client.py --url https://api-<id>.<your-domain>
"""
import argparse

import requests


def auth_headers():
    from metaflow.metaflow_config import SERVICE_HEADERS

    if "x-api-key" not in SERVICE_HEADERS:
        raise SystemExit("No Outerbounds token found. Run `outerbounds configure` first.")
    return dict(SERVICE_HEADERS)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="the API URL of the deployment")
    parser.add_argument("--text", default="this is good")
    args = parser.parse_args()

    resp = requests.post(
        args.url.rstrip("/") + "/api/score",
        json={"text": args.text},
        headers=auth_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    print(resp.json())


if __name__ == "__main__":
    main()
