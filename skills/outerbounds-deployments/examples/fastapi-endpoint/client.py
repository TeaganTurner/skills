"""Call an API-auth Outerbounds Deployment from Python.

Needs `pip install outerbounds requests`, plus either `outerbounds configure` (laptop,
workstation) or a Metaflow task on Kubernetes/Argo (which provides
METAFLOW_SERVICE_HEADERS). Metaflow's SERVICE_HEADERS covers both cases.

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
    parser.add_argument("--url", required=True, help="deployment URL printed by `app deploy`")
    parser.add_argument("--text", default="this is good")
    args = parser.parse_args()

    resp = requests.post(
        args.url.rstrip("/") + "/predict",
        json={"text": args.text},
        headers=auth_headers(),
        timeout=30,
    )
    resp.raise_for_status()
    print(resp.json())


if __name__ == "__main__":
    main()
