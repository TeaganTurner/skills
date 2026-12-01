# Code ground truth: `outerbounds app` (outerbounds 0.12.56, ob-metaflow-extensions 1.6.37)

Phase 1 (Gather), 2026-12-01. Code wins over docs (D03). This file cites code and does not
copy it.

**Status markers:**
- **[V]** verified by running an offline probe (`research/probes/`, outputs in
  `notes/verify-2026-12-01-probe_*.txt`, details in `verify-log.md`).
- **[R]** read in the source only.
- **[I]** inference: backend behaviour that isn't visible in client code.

**Path prefixes** (under `deployments/.venv/lib/python3.12/site-packages/`):

| Prefix | Path |
| --- | --- |
| `OBA` | `outerbounds/apps/__init__.py` |
| `CLI` | `outerbounds/apps/cli.py` |
| `CORE` | `metaflow_extensions/outerbounds/plugins/apps/core/` |
| `UC` | `CORE/config/unified_config.py` |
| `CU` | `CORE/config/config_utils.py` |
| `CAP` | `CORE/capsule.py` |
| `DEP` | `CORE/dependencies.py` |
| `PKG` | `CORE/code_package/code_packager.py` |
| `DPL` | `CORE/deployer.py` |
| `SM` | `CORE/_state_machine.py` |
| `AC` | `CORE/app_config.py` |

`APPS/app_cli.py` is empty. `APPS/deploy_decorator.py`, `app_utils.py` and
`supervisord_utils.py` are legacy workstation code, not used by platform deployments.

---

## 1. Command surface

- **Subcommands:** `outerbounds app` has `deploy`, `list`, `delete`, `suspend`, `resume`,
  `info` and `logs` (OBA:195-203) [V for deploy's option list].
- **Group options** go before the subcommand: `--perimeter`, `-d/--config-dir` (default
  `$METAFLOW_HOME` or `~/.metaflowconfig`), `-p/--profile` (OBA:149-166).
- **The group callback needs a Metaflow config** and resolves the perimeter and API server
  before any subcommand runs, even for `--help`. It also creates `./.ob_apps` in the cwd
  (OBA:168-192) [V: Phase 0 smoke test, D12].
- **deploy options** [V, `probe_cli` lists them all]:
  - `--config-file`
  - `--name`, `--port`, `--description`, `--app-type`, `--image`
  - `--tag K=V`, `--secret`, `--compute-pools`, `--env K=V` (all repeatable)
  - `--cpu`, `--memory`, `--gpu`, `--disk`, `--shared-memory`
  - `--auth-type`, `--public-access/--private-access`
  - `--fixed-replicas`, `--min-replicas`, `--max-replicas`, `--scaling-rpm`
  - `--dep-from-requirements`, `--dep-from-pyproject`, `--python`
  - `--package-src-path`, `--package-suffixes`
  - `--no-deps`, `--force-upgrade`, `--skip-code-package`
  - `--capsule-type`, `--proxy-*`
  - `--url-slug`, `--url-slug-prefix`, `--url-slug-suffix`, `--generate-static-url`
  - `--persistence`, `--project`, `--branch`
  - `--readiness-condition` (`at_least_one_running|all_running|fully_finished|async`)
  - `--readiness-wait-time` (default 15), `--deployment-timeout` (default 600),
    `--no-loader`, `--status-file`
  - positional `COMMAND`
- **Options that don't exist:** `--pypi` and `--conda` are hidden, so they aren't flags
  (UC:723-771, cli_generator.py:67) [V: `No such option: --pypi`]. The schema YAML and
  both docs pages list them.
- **Fields with no CLI flag:**
  - `commands`: use `--` instead (UC:1267-1274)
  - `suspend`, `models`, `data` (UC:1333-1337, 1520-1531)
  - `HealthCheckConfig` (UC:289-329) is not part of the config, so there is no
    health-check path setting at all [R]

## 2. Config fields, types, defaults (CoreConfig, UC:1161-1544)

- **Required:** `name`, matching `^[a-z0-9-]+$` with length ≤150 (UC:946-953) [V], and
  `port`, an int in 1-65535 (UC:956-959) [V].
- **Types are strict:** `port: "8000"` raises
  `ValueError: Value 8000 is not of type <class 'int'> for the field port`. This is a bare
  ValueError, not wrapped in AppConfigError (CU:377-381) [V].
- **Defaults applied at `commit()`** [V, `probe_validate` "minimal"]:
  - cpu `"1"`, memory `"4Gi"`, disk `"20Gi"`
  - auth `{type: Browser, public: true}`
  - replicas `{fixed: 1}`, scaling rpm `60`
  - persistence `"none"`, project/branch `__unassigned__`
- **Replica defaults:** `min` without `max` sets `max = min` (UC:606-620) [V]. So
  `min: 2` gives a fixed 2, not autoscaling.
- **Resources** (UnitParser, UC:96-169):
  - memory and shared_memory: `^\d+(\.\d+)?(Ki|Mi|Gi|Ti|Pi|Ei)$`, case-sensitive.
    `40G`, `4gi` and `2GB` are rejected [V].
  - A bare integer for **memory or disk gets `Mi` appended**: `disk: 20` → `20Mi`,
    `memory: 512` → `512Mi` [V].
  - cpu: `^(\d+(\.\d+)?(m|n)?|\d+(\.\d+)?)$`, so `500m` works [V].
  - gpu: an integer count, `^\d+$` [V].
  - An invalid shared_memory reports the error as `memory` (UC:284) [V].
- **auth.type** is an enum `Browser/API/BrowserAndApi`, case-sensitive.
  - `BrowserAndAPI` (the docs spelling) gives `Configuration field type has invalid value
    BrowserAndAPI. Value must be one of: Browser/API/BrowserAndApi` [V].
  - Lowercase `api` is rejected [V].
  - On the CLI: `'BrowserAndAPI' is not one of 'Browser', 'API', 'BrowserAndApi'.` [V]
- **auth.public:** default true. Flags are `--public-access/--private-access`
  (UC:346-356) [R].
- **persistence:** enum `none/postgres`, lowercase. `Postgres` is rejected [V].
- **tags:** a list of single-key dicts in YAML (`- team: ml`) [V].
  - Strings (`- team:ml`, the CLI docs' form) give `Tags must be a list of dictionaries
    with one key and the value must be a string.` [V]
  - The CLI form is `--tag team=ml`. `--tag team:ml` gives `'team:ml' is not a valid
    key=value pair` [V].
- **package:**
  - `src_paths` (a list) and `suffixes` (a list).
  - `src_path` (singular, used in tutorials 5 and 7) is **silently ignored** [V].
- **Unknown keys are silently ignored:** `resource:`, `peristence:` and
  `resources.ephemeralStorage` all validate OK and do nothing (CU:934) [V].
- **Fields not in the docs:** `capsule_type` (`Standard/Proxy`, no code default) and
  `proxy.*` (UC:1385-1409, 395-437); `url_slug_prefix/suffix` (UC:1433-1479); `suspend`;
  `skip_code_package`; `models`/`data` (experimental) [R].

## 3. Validation rules (exact messages) [V unless noted]

| Rule | Message |
| --- | --- |
| fixed with min/max | `Fixed replicas cannot be set when min or max replicas are set` |
| max without min | `If max replicas is set then min replicas must be set too.` |
| min > max | `Min replicas cannot be greater than max replicas` [R] |
| negative counts | `Fixed/Min/Max replicas cannot be less than 0` [R] |
| scale to zero | `min: 0, max: N` is **valid**. There is no rule against it, and `fixed: 0` passes too [V for min 0] |
| requirements + pyproject | `Cannot set from_requirements_file and from_pyproject_toml at the same time` [R] |
| file deps + pypi/conda | `Cannot set pypi or conda when from_requirements_file or from_pyproject_toml is set` |
| pypi + conda | `Cannot add dependencies from pypi and conda at the same time. Please use only one.` |
| `no_deps` without `image` | **Allowed.** The CLI docs say "Must be used with `--image`". Without an image, the platform default image is used (DEP:52) [V allowed] |
| url_slug + generate_static_url | `url_slug and generate_static_url cannot both be set, since they are two ways of deciding the same URL. …` |
| url_slug `c-…` | ``url_slug cannot start with `c-`, that prefix is reserved for generated URLs.`` |
| url_slug format | ≤59 characters, `^[a-z0-9]([-a-z0-9]*[a-z0-9])?$` (UC:891-919) [R] |
| secrets | Validated **over the network** at commit: each secret is fetched and decoded on the deploying machine. ``Secret named `x` not found`` → `Secrets validation failed, …` (UC:983-1006, validations.py:7-13) [R] |
| src_paths | ``Path does not exist : `p` `` / ``Path is not a directory : `p` ``. Relative to the **cwd**, not the config file (UC:859-879) [R] |
| CLI-only check | `--skip-code-package` without `--no-deps`: `Cannot use --skip-code-package without --no-deps. …` (CLI:475-480) [R] |
| CLI-only check | No command and no `--no-deps`: `No command provided. Either specify a command after '--' (e.g., outerbounds app deploy --name myapp -- python app.py) or use --no-deps to rely on the container's entrypoint.` (CLI:482-488). This isn't checked inside `commit()` [V that commit passes with no command]. |
| CLI-only check | project/branch must be set together, checked **after** the image bake and upload (CLI:651-660) [R] |

**Error wrapping:**
- `The configuration is invalid. \n\n\tException: …` and `The configuration is missing
  the following required fields: …` (AC:63-75).
- The CLI prints `Deployment failed: [ClassName]: message` (CLI:807-822).
- Errors from `list`, `delete`, `info` and `logs` aren't caught, so they show as
  tracebacks [R].

## 4. CLI flags vs config file (merge)

`--config-file` loads first, then the CLI options are merged in as overrides (AC:118-128,
CU:763-851) [V]:

| Kind | Behaviour | Evidence |
| --- | --- | --- |
| Scalars (`--port`, `--cpu`, `--auth-type`, …) | CLI overrides the file | [V] `--port 9000` over file 8000 |
| Lists (`--tag`, `--secret`, `--compute-pools`, `--package-src-path`, `--package-suffixes`) | **Appended** to file values. The CLI can't remove a file entry. | [V] tags `[{team: ml}, {env: prod}]` |
| Dicts (`--env`) | Merged key-wise; CLI wins on collisions | [V] `{A: 1, B: cli, C: 3}` |
| `commands` (`--` vs file) | **Error if both are given** | [V] `CLI Overrides are not allowed for the following fields: commands.` |
| `dependencies.*` file + CLI (same key) | Error (not_allowed) | [V] `from_requirements_file`. A CLI flag is allowed when the file doesn't set the key [V]. |
| Absent CLI flags | Don't clobber file values | [V] |

So configuration.md is wrong to say deps have "no CLI override". The `--dep-*` and
`--python` flags exist; only `pypi`/`conda` lack flags.

## 5. Parsing details [V]

- **The `--` command:** the argv after `--` is `shlex.join`ed into **one** string
  (CLI:251-263).
  - `-- python main.py --arg1 "value with space"` → `python main.py --arg1 'value with
    space'`.
  - `-- "python a.py && python b.py"` → `'python a.py && python b.py'`. This is one quoted
    token, so bash looks for a program with that whole name. Broken.
  - `-- bash -c "a && b"` works.
- **Without `--`:**
  - `deploy --name a --port 8000 python app.py --port 9000` makes the deploy port **9000**
    (deploy swallows the app's flag).
  - `streamlit run app.py --server.port 8501` gives `No such option: --server.port`.
- **`--compute-pools`:** repeat the flag. `--compute-pools p1,p2` gives `["p1,p2"]`, a
  single bogus pool name. configuration.md is wrong to call it comma-separated.
- **`--package-suffixes`:** comma-separated, single-use. Repeating the flag means the last
  one wins: `--package-suffixes .sql --package-suffixes .yaml` gives `[".yaml"]`. The CLI
  docs' repeated-flag example is wrong.
- **`--env K=V`:** the value goes through `json.loads`, so `true` becomes bool and `5`
  becomes int.
- **Values reach the container via `str()`:** YAML or CLI `true` arrives as **`"True"`**,
  `null` as `"None"`, and dicts as JSON (CAP:250-268). Quote values in YAML (`"true"`).

## 6. Runtime command execution [R]

- Every `commands` entry is joined with `\n` after `set -eEuo pipefail`, base64-encoded,
  written to `./_ob_app_run.sh`, **`cat`ed to the logs**, then run by bash (CAP:231-248).
- **Consequences:**
  - The steps run sequentially. A non-zero exit aborts the rest.
  - An unset `$VAR` aborts the script (`-u`).
  - A long-running step blocks every later step, so the server must be the **last**
    command.
  - Any secret inlined into a command is printed to the worker logs.
- With `--no-deps` and no command, the image's ENTRYPOINT/CMD is used
  (`use_base_image_command`; CLI:493-495, CAP:380-387).
- Programmatic-only `use_base_image_command: true` can sneak in through YAML
  (`from_dict` ignores `available_in`) [R].

## 7. Code packaging [V where marked]

- **Default suffixes** (PKG:18-32) [V]: `.py .txt .yaml .yml .json .html .css .js .jsx .ts
  .tsx .md .rst`.
  - Not packaged by default: `.toml` (so `pyproject.toml` and `.streamlit/config.toml`),
    `.sh`, `.csv`, `.sql`, `.pkl`, `.safetensors`, `.ipynb`, images [V for several].
- **`suffixes` replaces the defaults** (PKG:173) [V].
  - `suffixes: [.sql, .txt]` packages **no `.py` files**.
  - The schema help says "suffixes to add" (UC:855), which is wrong.
- **What gets packaged:**
  - Default src path is the cwd (CLI:507-514).
  - Structure is kept relative to each src path, without the src dir's own name; several
    src paths are flattened into one tar root (PKG:543-544, 590-604) [V for one path].
  - Hidden dirs are skipped (any path containing `/.`). `.gitignore` is **not** honored,
    so a non-hidden `venv/` or `node_modules/` gets packaged [R].
  - No size limit [R].
- **`--package-src-path .` mangles every filename:** `app.py` becomes `apppy`, because
  `str.replace(".", "")` runs on the path (PKG:544) [V]. `./` and absolute paths are fine
  [V]. The tutorials use `src_path: ./`, which is the ignored singular key anyway.
- **Upload:** `<DATASTORE_SYSROOT>/mf.obp-apps/<sha[:2]>/<sha>`, content-addressed
  (PKG:199-200, AC:13) [R].
- **`skip_code_package: true`** needs `no_deps` on the CLI [R].

## 8. Dependencies and image baking [R]

- **Auto-detection** (CLI only) runs when no deps are configured and `no_deps` is off. It
  looks at the **top level of each src path** for `pyproject.toml` (preferred) or
  `requirements.txt` (CLI:345-355, 529-576).
- **Order of precedence:** `from_requirements_file` → `from_pyproject_toml` → `pypi` →
  `conda` → `anaconda` (DEP:63-83). They're mutually exclusive (§3).
- **Python version:** the CLI bakes with the **local interpreter's** `X.Y.Z` unless
  `dependencies.python` or `--python` is set (DEP:53, 85-86).
  - `requires-python` and `python==` lines are ignored: the code reads key
    `python_version` but the parser returns `python` (DEP:68,75 vs
    `metaflow/plugins/pypi/parsers.py:145`).
- **Base image:** `image`, or the platform `KUBERNETES_CONTAINER_IMAGE`. Deps are baked
  **on top of** it. With `no_deps`, or no packages, the image is used as-is (DEP:52,
  88-118).
  - The tutorial-9 README confirms baked deps land on `PYTHONPATH` ahead of the image's own
    site-packages and can shadow them. The fix is `no_deps: true` plus pip-installing
    inside `commands`.
- **Platform pins override yours:** `requests>=2.21.0` (and `boto3` on S3) are
  `.update()`d over the user's pypi dict (DEP:100-104) [V the update call exists].
- **pyproject:** only `[project].dependencies` is read. Poetry-style deps give an empty
  set, so nothing is baked. Requirement lines like `-r`, `--index-url` and `-e` fail with
  `Not a valid PEP 508 requirement` (parsers.py:63-69, 135-136).
- **Bake cache:** `./.ob_apps/<name>/image_cache` (CLI:205-211). The image is baked
  **before** the code is packaged.

## 9. Secrets and environment [R]

- `secrets` are sent as `resourceIntegrations: [{name}]` (CAP:411-413). Injection into the
  container is done by the backend [I]: per the deep-dive docs, the integration's keys
  become env vars.
- The deploying machine must be able to read each secret (§3).
- `environment` has no reserved names and no validation (UC:1252-1266).
- **The client injects no platform env vars:** no `PORT`, `METAFLOW_SERVICE_*` or `OB_*`.
  The payload carries only the user's `environment` (CAP:402-437). Whatever the backend
  adds isn't visible here [I].
  - Tutorial 7's `generate_pg_url.py` reads `$METAFLOW_HOME/config.json` inside the app,
    which suggests the platform mounts a Metaflow config [I].
- `OBP_AWS_DEPLOYMENT_IDENTITY` (deep-dive docs) appears in no installed package. It is
  backend-only [I].

## 10. Deploy lifecycle, redeploy, readiness [R]

1. **Validate:** `AppConfig.from_file` or `from_cli`, then `update_from_cli_options`, then
   `commit` (CLI:453-468).
2. **CLI pre-flight checks** (§3).
3. **Bake** (Fast Bakery).
4. **Package and upload** the code.
5. **Check project/branch pairing.**
6. **Look up an existing app** by perimeter + project + branch + name.
7. **POST** the capsule. There is no separate update call: redeploying with the same
   identity upserts [I].
8. **Wait for readiness** (CLI:436-822, CAP:493-611, 1032-1215).

**Redeploy and `--force-upgrade`:**
- **Update in progress:** without `--force-upgrade`, the CLI raises `{App|Endpoint} is
  currently being upgraded. Upgrade was launched by X. If you wish to force upgrade, you
  can do so by providing the `--force-upgrade` flag.` (CLI:681-697).
- `--force-upgrade` skips that check and sends `forceUpdate: true` (CAP:435).

**Readiness:**
- Workers must be running, **and** the update must be finished, **and** the backend must
  report `readyToServeTraffic` (SM:285-305).
- A worker in CrashLoopBackOff or Failed means failure. The CLI fetches the previous
  container's logs: `💥 Worker ID (…) is crashlooping.` (CAP:1121-1143).
- Workers running but never ready (a port or bind mismatch [I]) logs `💊 Workers are
  running. Waiting for … to be ready to serve traffic...`, then fails with
  `AppReadinessException` and lines like `❌ Timed out after 600s waiting for readiness
  condition …` (SM:513-558).
- `--deployment-timeout` counts poll iterations, so wall time runs longer than the number
  given (CAP:1062-1066).
- With `min_replicas: 0`, the traffic-readiness check is skipped (CAP:1186-1205).
- `--readiness-condition async` returns immediately.

**URLs:**
- The URL printed is the backend's `outOfClusterUrl` (CAP:43-52, 831-835).
- "App" in messages means Browser auth; "Endpoint" means API or BrowserAndApi
  (CAP:841-849).
- Per the url_slug help: `ui-<slug>` for browser-only auth, `api-<slug>` otherwise
  (UC:1421-1423).
- Generated IDs start with `c-`. `info` shows both the External and the Internal (in-cluster)
  URL.

**Identity:**
- An app is identified by perimeter + project + branch + name.
- The CLI has **no automatic link to Metaflow `@project`**; pass `--project/--branch`
  explicitly.
- **`delete --name X` without project/branch deletes every app named X** in every project
  and branch, after a yes/no prompt. `--auto-approve` skips the prompt (CLI:915-973).
- `info --name` and `logs --name` default to `__unassigned__` (CLI:1058-1060, 1277-1278).
- `list` shows the auth type in a column labelled "App Type" (CLI:826-857).

## 11. Calling an endpoint (client auth) [R]

- **Header:** `x-api-key: <METAFLOW_SERVICE_AUTH_KEY>`. Metaflow builds `SERVICE_HEADERS`
  from the `METAFLOW_SERVICE_HEADERS` config/env plus `x-api-key`
  (`metaflow/metaflow_config.py:290-293`).
- **Where the token comes from, by context:**

  | Context | Source |
  | --- | --- |
  | Laptop or workstation | Config file via `init_config()`, which returns `{}` when there's no config file |
  | `@kubernetes` task | No config file, so use env `METAFLOW_SERVICE_HEADERS` (JSON with `x-api-key`), set by the launcher (`metaflow/plugins/kubernetes/kubernetes.py:243-247`) |
  | Argo Workflows | The same env, **baked into the template at `argo-workflows create`**, so scheduled runs carry the deployer's token (`metaflow/plugins/argo/argo_workflows.py:3093-3095`) |

  The robust pattern is therefore: config if present, else the env fallback. This is the
  tutorials' `auth()`, which is missing `import json` in tutorial 0.
- **Simplest helper:** `from metaflow.apps import AppDeployer`;
  `app = AppDeployer.list_deployments(name=…)[0]`; `requests.get(app.public_url,
  headers=app.auth())`.
  - `DeployedApp.auth()` returns Metaflow's global `SERVICE_HEADERS` dict, and raises
    `Only API auth style is supported for accessing auth headers` for Browser apps
    (DPL:1430-1460).
- **`internal_url` (http)** needs no auth headers from inside the cluster
  (DPL:1507-1530).
- **Browser-auth apps can't be called programmatically.** Use `API` or `BrowserAndApi`.

## 12. Programmatic API [R]

- `from metaflow.apps import AppDeployer, DeployedApp, bake_image, package_code`.
- **`AppDeployer(...)`** (same fields as CoreConfig, minus `dependencies`/`package`):
  - `.deploy(readiness_condition, max_wait_time=600, readiness_wait_time=60)` returns a
    `DeployedApp`.
  - Unlike the CLI, you must `bake_image()` and `package_code(src_paths=[...])` yourself,
    and pass `image=`, `code_package=` (DPL:451-470, 850-915).
- **`DeployedApp`:** `public_url`, `internal_url`, `auth()`, `logs()`, `info()`,
  `scale_to_zero()`, `delete()`.
- **`@app_deploy(cleanup_policy=none|scale_down|delete)`** is a FlowMutator for deploying
  from flows, exposing `current.apps` (`CORE/app_deploy_decorator.py`). It doesn't set the
  app's project/branch.

## 13. Persistence (postgres) [R/I]

- The client only sends `persistence: "postgres"` (`CORE/experimental/__init__.py:9-11`).
- Per the tutorial 7 README and `plugins/optuna/__init__.py:33-56`:
  - Postgres runs at `localhost:5432` inside the app.
  - db and user are both `userspace_default`.
  - The password is the Metaflow token (`x-api-key`).
  - Data survives redeploys [I].

## 14. Offline validation hook (plan Task 10) [V]

All of these ran with an empty `METAFLOW_HOME` and `__REMOTE_CONFIG_HAS_BEEN_RESOLVED__='{}'`
set before import. No network was used.

1. **Config file:** `AppConfig.from_file(path)`, then `.commit()`, then `.to_dict()`
   (`probe_validate.py`).
2. **Deploy argv:** `outerbounds.apps.cli.deploy.make_context("deploy", argv).params`
   parses with the real click command and never invokes the callback. Then
   `parse_cli_commands`, then `from_file` + `update_from_cli_options` (or `from_cli`),
   then `commit` (`probe_cli.py`). This reproduces the CLI's parse, merge and validate
   steps exactly.
3. **Not covered offline:**
   - `secrets` validation, which needs the network (strip `secrets` before validating,
     and check names separately)
   - the CLI-only pre-flight checks at CLI:470-488 and 651-660 (re-implement them as
     grader checks, citing the lines)
   - baking, upload, and backend readiness
4. **Packaging:** `CodePackager.default_package_create([paths], suffixes, {})` returns the
   exact tar bytes that would be uploaded, so graders can assert which files ship
   (`probe_package.py`).
