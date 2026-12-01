#!/usr/bin/env bash
# Deploy vLLM. The first start downloads model weights before the port opens, so raise
# the readiness timeout (or use --readiness-condition async and watch `app list`).
# verify: config config.yaml
# verify: deploy
# verify: no-serve needs a GPU and the vLLM image
# verify: client client.py --url {url}
# expect: no_deps is True and image.endswith("vllm-openai:latest")
# expect: resources.gpu == "1" and resources.shared_memory == "8Gi"
# expect: compute_pools == ["gpu-pool"] and secrets == ["hf-token"]
# expect: "--host 0.0.0.0 --port 8000" in commands[0]
set -euo pipefail
cd "$(dirname "$0")"

outerbounds app deploy --config-file config.yaml --deployment-timeout 1800
