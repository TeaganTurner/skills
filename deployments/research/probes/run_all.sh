#!/usr/bin/env bash
# Rerun every offline probe against the pinned deployments/.venv (Phase 1 verify log).
# No network, no credentials: METAFLOW_HOME points at an empty dir, and the probes set
# __REMOTE_CONFIG_HAS_BEEN_RESOLVED__='{}' so the Outerbounds config init is skipped.
# Usage: deployments/research/probes/run_all.sh [OUT_DIR]
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="$HERE/../../.venv/bin/python"
OUT="${1:-$HERE/../notes}"
EMPTY="$(mktemp -d)"
STAMP="$(date +%Y-%m-%d)"
for p in probe_validate probe_cli probe_runtime probe_package; do
  env -u METAFLOW_PROFILE -u OBP_CONFIG_DIR METAFLOW_HOME="$EMPTY" "$PY" "$HERE/$p.py" \
    > "$OUT/verify-$STAMP-$p.txt" 2>&1
  echo "$p -> $OUT/verify-$STAMP-$p.txt"
done
