#!/usr/bin/env bash
# Run the flow against the deployment named my-endpoint (see ../fastapi-endpoint).
# Add `--with kubernetes` to run the step on the cluster; the auth code is unchanged.
# verify: flow flow.py run --url {url}
# verify: api metaflow.apps.AppDeployer.list_deployments name
# verify: api metaflow.apps.DeployedApp.public_url
set -euo pipefail
cd "$(dirname "$0")"

python flow.py run --app my-endpoint
