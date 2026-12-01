#!/usr/bin/env bash
# Deploy the dashboard; open the printed URL in a browser.
# verify: config config.yaml
# verify: deploy
# verify: serve 8501 /_stcore/health
# expect: port == 8501 and auth.type == "Browser"
# expect: replicas.min == 0 and replicas.max == 2
# expect: dependencies.pypi["streamlit"] == "1.45.1" and dependencies.python == "3.12"
# ships: app.py
set -euo pipefail
cd "$(dirname "$0")"

outerbounds app deploy --config-file config.yaml
