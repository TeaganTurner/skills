# Environment: `outerbounds-deployments`

Recorded 2026-12-01 (Phase 0). Sources and `.venv` are gitignored, so rebuild them from
these pins.

## Sources (`deployments/sources/`)

| Source | Pin | Notes |
| --- | --- | --- |
| `inference-examples/` | `b653c456d34a25e5cdd6f466ecfb8334160a99bd` (2026-08-13, "Merge pull request #3 from outerbounds/utkarsh/voice") | https://github.com/outerbounds/inference-examples. No LICENSE file: cite it, don't copy it (D03). |
| `Deployments CLI Reference Markdown` | sha256 `b9c48607085aec1e7782a628b95ce501c380786b15602973da092470ee360be8` (10201 bytes, 351 lines) | Outerbounds platform docs page `id: inference-cli-reference`, slug `/outerbounds/inference-cli-reference`. Supplied by the user on 2026-12-01 (D09). No file extension. |
| `Deployments deep dive markdown` | sha256 `e83f698082ca5e0da39951ea2f20618395be36c3203c755c48078533c16cbe49` (13379 bytes, 294 lines) | Outerbounds platform docs page `id: inference-deep-dive`, slug `/outerbounds/inference-deep-dive`. Supplied by the user on 2026-12-01 (D09). No file extension. Line 1 is a stray title line before the frontmatter. |

Both pages link to an `inference-configs.md` page (the config-file docs) that wasn't
supplied (D11).

## Verification venv (`deployments/.venv`)

- CPython 3.12.4, built with uv 0.10.12.
- `outerbounds==0.12.56` (PyPI, License: Proprietary). It pulls in:
  - `ob-metaflow==2.19.39.2`
  - `ob-metaflow-extensions==1.6.37`
  - `ob-metaflow-stubs==6.0.12.56`
  - `ob-project-utils==0.2.42`
- Local serving stack: `fastapi==0.165.0`, `uvicorn==0.55.0`, `streamlit==1.67.0`,
  `flask==3.0.2` and `Werkzeug==3.0.1` (hello-world pins), `requests==2.34.2`,
  `pyyaml==6.0.4`.

Rebuild:

```bash
uv venv deployments/.venv --python 3.12
uv pip install --python deployments/.venv/bin/python "outerbounds==0.12.56" \
  fastapi uvicorn streamlit requests pyyaml flask==3.0.2 Werkzeug==3.0.1
```

## Where the code lives (for Gather)

- **CLI entry:** `outerbounds/apps/__init__.py` (the `app` click group) and
  `outerbounds/apps/cli.py` (1399 lines). It imports `metaflow.ob_internal.app_core`.
- **App core:** `metaflow_extensions/outerbounds/plugins/apps/core/` in
  `ob-metaflow-extensions`. This includes:
  - `config_schema.yaml` and `validations.py`
  - `app_config.py`
  - `config/` (`unified_config.py`, `cli_generator.py`, `schema_export.py`,
    `typed_configs.py`)
  - `dependencies.py`, `secrets.py`, `code_package/`, `capsule.py`, `deployer.py`

## Smoke tests (2026-12-01)

Every CLI command ran with `METAFLOW_HOME` pointed at an empty temp dir, so no real
Outerbounds config or credentials were read.

| Test | Result |
| --- | --- |
| `outerbounds --help` | OK: lists `app`, `configure`, `fast-bakery`, `perimeter`, … |
| `outerbounds app deploy --help` | **Fails without a Metaflow config:** `Exception: Unable to locate metaflow config at '<METAFLOW_HOME>/config.json')`. The `app` group callback calls `resolve_perimeter_and_api_server` (`outerbounds/apps/__init__.py:181`, then `utils/metaflowconfig.py:70`) before it parses subcommands, `--help` included. |
| tutorial-0 hello-world app (`PORT=8765 python main.py`) | OK: `GET /` returned `{"message":"Hello, World!"}`, and `GET /api/health` returned `{"status":"healthy"}`. |

**Consequence for D05/D06 (plan Task 10):** the deploy command can't be parsed through
the real CLI entry point without a Metaflow config. Candidate offline hooks for Gather to
confirm:

1. Validate configs against `config_schema.yaml` / `validations.py` directly.
2. Build the click command from `config/cli_generator.py` without the `app` group
   callback.
3. A dummy `config.json` in the sandbox `METAFLOW_HOME`, if the parse needs no network.
