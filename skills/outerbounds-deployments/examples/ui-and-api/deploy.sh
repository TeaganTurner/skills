#!/usr/bin/env bash
# Deploy one app with both browser and API access.
# verify: config config.yaml
# verify: deploy
# verify: serve 8000 /api/health
# verify: client client.py --url {url}
# expect: auth.type == "BrowserAndApi"
# expect: replicas.min == 1 and replicas.max == 2
# ships: main.py requirements.txt
set -euo pipefail
cd "$(dirname "$0")"

outerbounds app deploy --config-file config.yaml
