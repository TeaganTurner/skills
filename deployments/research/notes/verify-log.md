# Verify log: `outerbounds-deployments` (Phase 1)

Claims checked by running them, 2026-12-01.

**Environment and rerun:**
- `deployments/.venv` with outerbounds 0.12.56 and ob-metaflow-extensions 1.6.37.
- Empty `METAFLOW_HOME`, with `METAFLOW_PROFILE` and `OBP_CONFIG_DIR` unset, and
  `__REMOTE_CONFIG_HAS_BEEN_RESOLVED__='{}'`. No network, no credentials.
- Rerun with `deployments/research/probes/run_all.sh`. Raw output is in
  `notes/verify-2026-12-01-probe_{validate,cli,runtime,package}.txt`.

| # | Claim (source) | Result | Probe |
| --- | --- | --- | --- |
| V01 | `outerbounds app deploy --help` works without a platform config | **False.** Fails with `Unable to locate metaflow config at '<dir>/config.json')` | Phase 0 smoke test (environment.md) |
| V02 | Configs can be validated offline | **True:** `AppConfig.from_file` → `commit()` (secrets excepted) | validate |
| V03 | Deploy argv can be parsed offline with the real CLI | **True:** `deploy.make_context(...)` | cli |
| V04 | `auth.type: BrowserAndAPI` (CLI docs, deep-dive docs) | **Rejected.** Only `BrowserAndApi` is accepted, in YAML and on the CLI | validate, cli |
| V05 | Memory `40G` (tutorial 2) | **Rejected:** must be `Ki/Mi/Gi/…`. `4gi` and `2GB` are rejected too | validate, cli |
| V06 | Bare-number memory/disk | Accepted as **MiB**: `disk: 20` → `20Mi`, `memory: 512` → `512Mi` | validate |
| V07 | `resources.ephemeralStorage` (tutorials 2 and 4) | **Silently ignored** (unknown key) | validate |
| V08 | Unknown top-level keys (`resource:`, `peristence:`) | **Silently ignored**, no error | validate |
| V09 | `package.src_path` (tutorials 5 and 7) | **Silently ignored.** The key is `src_paths` | validate |
| V10 | `port: "8000"` | Rejected with a bare `ValueError` (type check) | validate |
| V11 | Uppercase or underscore in the name | Rejected: `must match regex ^[a-z0-9-]+$` | validate |
| V12 | `fixed` together with `min`/`max` | Rejected (exact message in code-ground-truth §3) | validate, cli |
| V13 | `max` without `min` | Rejected | validate |
| V14 | Scale to zero, `min: 0, max: 3` | Valid | validate |
| V15 | `min: 2` only | Becomes `min = max = 2`, i.e. no autoscaling | validate |
| V16 | No replicas set | Defaults to `fixed: 1`, rpm 60 | validate |
| V17 | requirements + pypi; pypi + conda | Rejected | validate |
| V18 | `no_deps` "must be used with `--image`" (CLI docs) | **False:** allowed without an image | validate |
| V19 | `url_slug` together with `generate_static_url` | Rejected (mutually exclusive) | validate |
| V20 | `url_slug: c-…` | Rejected (prefix reserved) | validate |
| V21 | `persistence: Postgres` | Rejected (lowercase only) | validate |
| V22 | Tags as `key:value` strings (CLI docs) | **Rejected** in YAML. The YAML form is a dict (`- team: ml`); the CLI form is `--tag team=ml`. `--tag team:ml` is rejected | validate, cli |
| V23 | Config `commands` together with `--` | **Error:** `CLI Overrides are not allowed for the following fields: commands.` | validate, cli |
| V24 | `--env` merges with file `environment` | Key-wise merge; CLI wins on collisions | cli |
| V25 | `--tag` merges with file tags | Appended | cli |
| V26 | `--port` over the file's port | CLI overrides | cli |
| V27 | Dependency file key set in both file and CLI | Error. A CLI flag is fine when the file doesn't set that key | validate, cli |
| V28 | `--pypi` flag exists (CLI docs, configuration.md) | **False:** `No such option: --pypi` | cli |
| V29 | `--compute-pools p1,p2` is comma-separated (configuration.md) | **False:** yields one pool named `p1,p2`. Repeat the flag | cli |
| V30 | `--package-suffixes` is repeatable (CLI docs) | **False:** comma-separated; a repeated flag keeps only the last value | cli |
| V31 | `--env DEBUG=true N=5` | Parsed with JSON (bool/int), then reaches the container as `"True"` / `"5"` | cli, package |
| V32 | YAML env `true` / `null` | Container receives `"True"` / `"None"`. Quoted `'true'` stays `"true"` | package |
| V33 | `-- "a && b"` as one quoted argument | Becomes one quoted token (broken). `-- bash -c "a && b"` works | runtime |
| V34 | Deploy options without `--` | Deploy swallows the app's `--port`; `--server.port` gives NoSuchOption | runtime |
| V35 | Default package suffixes | `.py .txt .yaml .yml .json .html .css .js .jsx .ts .tsx .md .rst`. Excluded: `.toml .sh .csv .sql .pkl .safetensors .ipynb`, hidden dirs | runtime, package |
| V36 | `suffixes` adds to the defaults (schema help: "suffixes to add") | **False:** it replaces them. `[.sql, .txt]` ships no `.py` | package |
| V37 | `--package-src-path .` | **Mangles names** (`app.py` → `apppy`). `./` and absolute paths are fine | package |
| V38 | `CommaSeparatedListType` unused for compute pools | Confirmed by V29 | cli |

## Not verifiable offline (needs the live spot-checks, plan Task 17)

These need a real deployment:
- what the backend injects into the container (Metaflow config, `PORT`)
- how secret keys become env vars
- the URL formats (`ui-`/`api-`)
- BrowserAndApi's two URLs
- postgres sidecar details
- that a `127.0.0.1` bind or wrong port causes the readiness timeout
- upsert-on-redeploy
- how `OBP_AWS_DEPLOYMENT_IDENTITY` behaves
