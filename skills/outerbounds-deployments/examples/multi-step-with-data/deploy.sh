#!/usr/bin/env bash
# Deploy a service whose startup runs a prepare step before the server.
# verify: config config.yaml
# verify: deploy
# verify: serve 8000 /prices/apple
# expect: len(commands) == 2 and commands[-1].startswith("uvicorn ")
# expect: ".py" in package.suffixes and ".csv" in package.suffixes
# expect: environment["LOG_JSON"] == "true"
# ships: prepare.py serve.py requirements.txt data/prices.csv queries/top_items.sql
# not-ships: config.yaml
set -euo pipefail
cd "$(dirname "$0")"

outerbounds app deploy --config-file config.yaml
