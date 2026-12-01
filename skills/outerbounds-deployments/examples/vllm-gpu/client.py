"""Chat with the vLLM deployment through its OpenAI-compatible API.

Needs `pip install outerbounds requests` and `outerbounds configure`, or a Metaflow task
on Kubernetes/Argo. (With the `openai` package instead: pass `base_url=<url>/v1`,
`api_key="unused"`, `default_headers=auth_headers()`.)

Usage: python client.py --url https://api-<id>.<your-domain> --prompt "Hello"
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
    parser.add_argument("--url", required=True)
    parser.add_argument("--model", default="meta-llama/Llama-3.2-1B-Instruct")
    parser.add_argument("--prompt", default="Say hello in five words.")
    args = parser.parse_args()

    resp = requests.post(
        args.url.rstrip("/") + "/v1/chat/completions",
        json={"model": args.model, "messages": [{"role": "user", "content": args.prompt}]},
        headers=auth_headers(),
        timeout=120,
    )
    resp.raise_for_status()
    print(resp.json()["choices"][0]["message"]["content"])


if __name__ == "__main__":
    main()
