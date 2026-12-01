#!/usr/bin/env bash
# Deploy the endpoint, then call it with client.py.
# verify: config config.yaml
# verify: deploy
# verify: serve 8000 /health
# verify: client client.py --url {url}
# expect: auth.type == "API"
# expect: replicas.min == 1 and replicas.max == 3 and replicas.fixed is None
# expect: replicas.scaling_policy.rpm == 120
# expect: commands == ["uvicorn main:app --host 0.0.0.0 --port 8000"]
# expect: resources.memory == "2Gi"
# ships: main.py requirements.txt
set -euo pipefail
cd "$(dirname "$0")"   # paths in config.yaml resolve from the current directory

outerbounds app deploy --config-file config.yaml

# Copy the URL printed at the end, then:
#   python client.py --url https://api-...
