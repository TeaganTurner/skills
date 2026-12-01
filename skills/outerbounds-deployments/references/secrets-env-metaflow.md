# Secrets, environment variables, Metaflow access

## Secrets

1. In the Outerbounds UI, open **Integrations** and create a secret (for example a
   "Custom" integration with key `HF_TOKEN`).
2. Reference it by integration name:

```yaml
secrets:
  - hf-token
```

3. In the app, read each key in the integration as an environment variable:
   `os.environ["HF_TOKEN"]`.

- On the CLI: `--secret hf-token` (repeatable; appended to the file's list).
- `deploy` checks every secret before deploying, by fetching it with **your** credentials.
  A wrong name fails with ``Secret named `x` not found``. Ask the user for the exact
  integration name.
- **Never** put secret values in `environment`, `--env`, `commands`, the code, or any
  committed file. `commands` are printed to the worker logs.
- **Unverified:** how keys are named inside the container. The docs say each key in the
  integration becomes an environment variable of the same name.

## Environment variables

```yaml
environment:
  MODEL_NAME: meta-llama/Llama-3.2-1B-Instruct
  MAX_BATCH: "16"
  DEBUG: "false"
```

```bash
outerbounds app deploy --config-file config.yaml --env MODEL_NAME=llama-3-8b
```

- **Values arrive as strings, converted with Python `str()`:** unquoted YAML
  `true`/`false`/`null` arrive as `"True"`/`"False"`/`"None"`. Quote every value you
  compare as text. Dicts and lists arrive as JSON.
- `--env` values are JSON-parsed first, then converted the same way, so
  `--env DEBUG=true` also arrives as `"True"`.
- `--env` merges with the file's `environment`; the CLI wins on the same key.
- Use them in `commands` as `$NAME`. An unset variable stops startup (`set -u`), so give
  defaults in code rather than in the shell.

## Reading Metaflow results from inside an app

Dashboards often read artifacts from flow runs with the Metaflow Client:

```python
from metaflow import Flow, namespace

namespace(None)                       # see runs from every user and production
run = Flow("TrainFlow").latest_successful_run
model = run.data.model
```

- Add `outerbounds` to the app's dependencies so the Metaflow Client and the Outerbounds
  extensions are installed.
- **Unverified:** that a deployed app gets Metaflow credentials automatically. The
  deploy client sends no Metaflow config. The tutorials (MLflow, Evidently) read
  `$METAFLOW_HOME/config.json` inside the app, which suggests the platform provides one.
  If Client calls fail with auth errors, check with your platform admin.
- Load expensive artifacts once at startup or cache them (`st.cache_resource` in
  Streamlit), not per request.
