# CLI and config reference

Checked against `outerbounds==0.12.56`. The config file and the CLI share one schema.
Unknown config keys are **silently ignored**, so check every key against this table.

## Every config key

| Config key | CLI flag | Type / default | Notes |
| --- | --- | --- | --- |
| `name` | `--name` | string, **required** | `^[a-z0-9-]+$`, at most 150 characters. Identifies the app (with project/branch); redeploying the same name updates it. |
| `port` | `--port` | int, **required** | 1–65535, unquoted. The app must listen here on `0.0.0.0`. |
| `description` | `--description` | string | |
| `app_type` | `--app-type` | string | Free-form label. |
| `image` | `--image` | string | Base image. Defaults to the platform image. Dependencies are baked on top unless `no_deps`. |
| `tags` | `--tag KEY=VALUE` (repeat) | list of one-key dicts | YAML: `- team: ml`. `--tag team:ml` and `- team:ml` strings are rejected. |
| `secrets` | `--secret NAME` (repeat) | list of strings | Integration names from the Outerbounds UI. Validated at deploy time (the deployer must be able to read them). |
| `compute_pools` | `--compute-pools NAME` (repeat) | list of strings | Repeat the flag. `a,b` is one pool named `a,b`. |
| `environment` | `--env KEY=VALUE` (repeat) | dict | Values become strings with `str()`: `true` becomes `"True"`, so quote them. CLI values are JSON-parsed first. |
| `commands` | everything after `--` | list of strings | Can't be given both ways. Steps run in order in one bash script under `set -eEuo pipefail`. |
| `resources.cpu` | `--cpu` | string, `"1"` | `"2"`, `"0.5"`, `"500m"`. |
| `resources.memory` | `--memory` | string, `"4Gi"` | `^\d+(\.\d+)?(Ki\|Mi\|Gi\|Ti\|Pi\|Ei)$`. A bare number means MiB. |
| `resources.gpu` | `--gpu` | string | Integer count. |
| `resources.disk` | `--disk` | string, `"20Gi"` | Same units as memory; a bare number means MiB. |
| `resources.shared_memory` | `--shared-memory` | string | Same units (errors about it name `memory`). |
| `auth.type` | `--auth-type` | `Browser` (default), `API`, `BrowserAndApi` | Case-sensitive. |
| `auth.public` | `--public-access` / `--private-access` | bool, true | |
| `replicas.fixed` | `--fixed-replicas` | int | Default is 1 when no replicas are set. |
| `replicas.min` / `replicas.max` | `--min-replicas` / `--max-replicas` | int | `min` alone means `max = min`. `max` alone is an error. |
| `replicas.scaling_policy.rpm` | `--scaling-rpm` | int, 60 | Requests per minute per worker before scaling up. |
| `dependencies.from_requirements_file` | `--dep-from-requirements` | path | Can't be set in both the file and the CLI. |
| `dependencies.from_pyproject_toml` | `--dep-from-pyproject` | path | Reads only `[project].dependencies`. |
| `dependencies.python` | `--python` | string | Defaults to **your local** Python version. Pin it. |
| `dependencies.pypi` / `dependencies.conda` | **none** | dict `{name: version}` | Config file only. `""` means any version. Only one of pypi or conda. |
| `package.src_paths` | `--package-src-path` (repeat) | list of dirs | Default is the current directory. Relative to the cwd, not the config file. Use `./`, never `.`. |
| `package.suffixes` | `--package-suffixes .a,.b` (comma list, single use) | list | **Replaces** the defaults. |
| `no_deps` | `--no-deps` | bool | Use the image as-is (no baking). Without a command, the image's own entrypoint runs. |
| `skip_code_package` | `--skip-code-package` | bool | Don't upload code. Requires `no_deps`. |
| `force_upgrade` | `--force-upgrade` | bool | Take over an in-progress update. Ask first. |
| `generate_static_url` | `--generate-static-url` | bool | See urls-persistence-projects.md. |
| `url_slug` | `--url-slug` | string | See urls-persistence-projects.md. |
| `persistence` | `--persistence` | `none` (default), `postgres` | See urls-persistence-projects.md. |
| `project` / `branch` | `--project` / `--branch` | string | Set both or neither. See urls-persistence-projects.md. |
| `suspend` | **none** | bool | Config file only. Prefer `outerbounds app suspend/resume`. |

Rarely needed: `capsule_type` (`Standard`/`Proxy`) with `proxy.*` (expose an existing
in-cluster service), and `url_slug_prefix`/`url_slug_suffix`.

## Combining a config file with CLI flags

```bash
outerbounds app deploy --config-file config.yaml --env MODEL_NAME=llama-3-8b --cpu 4
```

| Kind | Result |
| --- | --- |
| Scalars (`--port`, `--cpu`, `--memory`, `--auth-type`, `--fixed-replicas` …) | The CLI value wins |
| Lists (`--tag`, `--secret`, `--compute-pools`, `--package-src-path`, `--package-suffixes`) | Appended to the file's list. A flag can't remove a file entry. |
| `--env` | Merged key by key; the CLI wins on the same key |
| `commands` (after `--`) | Error if the file also has `commands:` |
| `--dep-from-requirements`, `--dep-from-pyproject` | Error if the file sets the same key; fine otherwise |
| Flags you don't pass | Leave the file's values alone |

## The start command

- `-- python serve.py --model m --port 8000`: the tokens after `--` are joined, shell-quoted,
  into one command string.
- Without `--`, deploy parses the app's flags itself. `--port 9000` would set the
  deployment port; `--server.port` fails with "No such option".
- For several steps, use a `commands:` list (the server last), or
  `-- bash -c "python download.py && vllm serve model --host 0.0.0.0 --port 8000"`.
- Under `set -eEuo pipefail`, any failing step or unset variable stops startup. Reference
  only variables you set in `environment`, or that come from `secrets`.
- The generated script is printed to the worker logs, so keep secret values out of
  commands.

## Other commands

These all accept `--name` or `--id`, plus `--project/--branch` for apps deployed with them.

```bash
outerbounds app list
outerbounds app list --format json
outerbounds app info --name my-endpoint
outerbounds app logs --name my-endpoint
outerbounds app logs --name my-endpoint --worker-id my-worker-id --previous
outerbounds app suspend --name my-endpoint
outerbounds app resume --name my-endpoint
outerbounds app delete --name my-endpoint --project my-project --branch main
```

- `list` shows Name, ID, Status (`Ready` / `Not Ready` / `Suspended`), "App Type" (this
  column actually shows the auth type), Port, Tags and URL.
- `delete --name X` matches X in **every** project and branch. It prompts yes/no;
  `--auto-approve` skips the prompt. Prefer `--id`, or add `--project/--branch`.
- `info --name` and `logs --name` search only apps without a project/branch unless you
  pass `--project/--branch`.
- `logs` asks you to pick a worker when there are several; pass `--worker-id` to choose.
  `--previous` shows the crashed container's logs.
- Group options go **before** the subcommand: `outerbounds app --perimeter X deploy …`,
  `outerbounds app -p profile list`.

## Deploy-only options

| Flag | Default | Use |
| --- | --- | --- |
| `--deployment-timeout N` | 600 | Seconds to wait for readiness (actual wall time runs a bit longer). Raise it for slow model loads. |
| `--readiness-condition` | `at_least_one_running` | `all_running`, `fully_finished`, or `async` (return immediately, then watch `app list`). |
| `--readiness-wait-time N` | 15 | Extra seconds watching for crashes after ready. |
| `--status-file PATH` | | Write the result (id, URL, replicas) as JSON, for CI. |
| `--no-loader` | | No spinner (CI logs). |

## Redeploys

- Same name (and project/branch) means an update in place. The URL stays the same unless
  you delete and recreate the app.
- If another update is still rolling out, deploy fails with "… is currently being
  upgraded. Upgrade was launched by …". Wait, or pass `--force-upgrade` after checking with
  whoever launched it.
- Every `outerbounds app` command creates a `.ob_apps/` cache folder in the current
  directory. It's hidden, so it never ships.

## Validation messages you may see

| Message (abridged) | Fix |
| --- | --- |
| `The configuration is missing the following required fields: port` | Add `port` (or `--port`) |
| `Value 8000 is not of type <class 'int'> for the field port` | Unquote the port |
| `Configuration field name has invalid value … must match regex ^[a-z0-9-]+$` | Lowercase letters, digits, hyphens |
| `Configuration field type has invalid value BrowserAndAPI …` | `BrowserAndApi` |
| ``Invalid value for `memory`. Must be of the format …`` | `"16Gi"`, not `16G` |
| `Fixed replicas cannot be set when min or max replicas are set` | Use one style |
| `If max replicas is set then min replicas must be set too.` | Add `min` |
| `Tags must be a list of dictionaries with one key …` | `- team: ml` |
| `Cannot set pypi or conda when from_requirements_file or from_pyproject_toml is set` | One dependency source |
| `CLI Overrides are not allowed for the following fields: commands` | The command goes either after `--` or in `commands:` |
| `No command provided. Either specify a command after '--' …` | Add a command, or `--no-deps` to use the image's entrypoint |
| ``Secret named `x` not found`` | Check the integration name in the UI |
| `url_slug and generate_static_url cannot both be set …` | Pick one |
