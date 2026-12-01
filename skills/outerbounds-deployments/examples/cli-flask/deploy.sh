#!/usr/bin/env bash
# Deploy with CLI flags only. Everything after `--` is the app's own command, so the
# second `--port 8000` goes to app.py, not to `outerbounds app deploy`.
# requirements.txt at the top of this folder is picked up automatically.
# verify: deploy
# verify: serve 8000 /
# expect: name == "my-flask-app" and port == 8000
# expect: commands == ["python app.py --host 0.0.0.0 --port 8000"]
# expect: environment == {"GREETING": "hello"}
# expect: tags == [{"team": "ml"}] and replicas.fixed == 1
# expect: resources.cpu == "500m" and resources.memory == "1Gi"
# ships: app.py requirements.txt
set -euo pipefail
cd "$(dirname "$0")"

outerbounds app deploy \
  --name my-flask-app \
  --port 8000 \
  --auth-type API \
  --cpu 500m \
  --memory 1Gi \
  --python 3.12 \
  --env GREETING=hello \
  --tag team=ml \
  --fixed-replicas 1 \
  -- python app.py --host 0.0.0.0 --port 8000
