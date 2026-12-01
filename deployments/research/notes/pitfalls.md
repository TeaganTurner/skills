# Pitfalls: `outerbounds-deployments`

Mistakes a user or agent is likely to make, each with evidence. Phase 1, 2026-12-01.
There's no public issue tracker with traffic (inference-examples has no issues of note), so
the evidence comes from:
- **code:** validation paths and runtime behaviour (`code-ground-truth.md`, §-refs)
- **verify:** reproduced offline (`verify-log.md`, V-refs)
- **docs:** mistakes made in the official docs and tutorials themselves (`docs-task-map.md`)

**Silent** means the mistake deploys (or validates) without error but behaves wrongly.
These are the eval candidates (PROCESS Phase 4).

| # | Pitfall | Silent? | Evidence |
| --- | --- | --- | --- |
| P01 | Config key typo or nonexistent key (`resource:`, `src_path`, `ephemeralStorage`, `peristence`) is ignored, so the setting never applies | **yes** | V07-V09; tutorials 2, 4, 5 and 7; deep-dive docs line 277 |
| P02 | `package.suffixes: [.sql]` meant to add SQL files, but it **replaces** the defaults: no `.py` ships, and the app crashes at start | **yes** (validates; fails at runtime) | V36; schema help "suffixes to add" (UC:855) is wrong |
| P03 | Non-default file types aren't shipped: `.toml` (`pyproject.toml`, `.streamlit/config.toml`), `.sh` start scripts, `.csv` data, `.pkl`/`.safetensors` models, `.sql` | **yes** | V35; tutorials 5 and 7 add `.sh` explicitly |
| P04 | `--package-src-path .` mangles every filename (`app.py` → `apppy`) | **yes** | V37 |
| P05 | App binds `127.0.0.1` or a port other than `port`: workers run, readiness never comes, timeout | deploy fails late (about 10 min) | code-ground-truth §10 [I]; tutorials always bind `0.0.0.0` |
| P06 | Port mismatch between `port:` and the start command (Streamlit 8501 vs 8000, gunicorn `--bind`) | same as P05 | tutorial 1 README note; tutorial 4 `--bind 0.0.0.0:8000` |
| P07 | `--` and config `commands` both given | no (error) | V23 |
| P08 | Multi-step commands passed as one quoted string after `--` (`-- "a && b"`) | deploy-time crash | V33 |
| P09 | App flags after the deploy flags without `--`: `--port` gets swallowed by deploy | **yes** (wrong port) | V34 |
| P10 | Server started before a setup step in `commands`, so later steps never run. Or an unset `$VAR` under `set -u` aborts startup | runtime | code-ground-truth §6 |
| P11 | Secret value hard-coded in `environment`/`--env`, or inlined in `commands`. It lands in the config/VCS, and commands are `cat`ed to the logs | **yes** | code-ground-truth §6, §9; deep-dive "Using Secrets" |
| P12 | Env value `true` arrives as `"True"`. Apps comparing `== "true"` misbehave | **yes** | V31, V32; tutorial 1 openwebui `WEBUI_AUTH: False` |
| P13 | `auth.type` spelled `BrowserAndAPI` (the docs spelling) | no (error) | V04 |
| P14 | Browser auth (the default) for an app meant to be called from code: a programmatic client gets the SSO page, and `DeployedApp.auth()` raises | **yes** (deploys fine) | code-ground-truth §11; DPL:1454-1457 |
| P15 | Client omits `x-api-key`, or only reads `~/.metaflowconfig` (fails inside `@kubernetes`/Argo tasks, which have only `METAFLOW_SERVICE_HEADERS`) | **yes** locally; fails remotely | code-ground-truth §11; tutorial 0 `auth()` |
| P16 | Tutorial `auth()` copied without `import json`: NameError on the fallback path | **yes** (only fails remotely) | tutorial 0 `client.py` |
| P17 | Memory `8G`/`8GB`/`8gi` | no (error) | V05 |
| P18 | Bare number `disk: 100` or `memory: 16` means **MiB** | **yes** | V06 |
| P19 | `fixed` combined with `min`/`max`, or `max` without `min` | no (error) | V12, V13 |
| P20 | `min: 2` alone (meant "at least 2, autoscale") gives a fixed 2 | **yes** | V15 |
| P21 | `fixed: N` when scale-to-zero was wanted, or `min: 0` for a latency-critical app (cold starts) | **yes** | V14; deep-dive "Scaling Workers" |
| P22 | GPU app without `gpu:` or without a GPU compute pool, or the pool doesn't have "Inference deployments" enabled | runtime (scheduling) | deep-dive line 195; tutorials 2, 3 and 6 |
| P23 | `--compute-pools a,b` gives a single pool named `a,b` | **yes** at validation; fails at scheduling | V29 |
| P24 | YAML tags as `- team:ml` strings, or `--tag team:ml` | no (error) | V22 |
| P25 | `--pypi`/`--conda` flags (from the docs) | no (error) | V28 |
| P26 | Prebuilt image (vLLM) plus an auto-detected `requirements.txt`: deps baked over the image shadow its packages and the server dies at import | runtime | tutorial 9 README; DEP:88-118 |
| P27 | requirements + pypi, or pypi + conda | no (error) | V17 |
| P28 | No `dependencies.python`: the image is baked with the deployer's local Python, and `requires-python` is ignored | **yes** | code-ground-truth §8 |
| P29 | Poetry-style `pyproject.toml` (no `[project].dependencies`): nothing is baked, so ImportError at start | runtime | code-ground-truth §8 |
| P30 | Paths in the config (`src_paths`, `from_requirements_file`) are resolved from the **cwd**, not the config's folder. Deploying from another dir packages the wrong tree | **yes** | code-ground-truth §3, §7 |
| P31 | `url_slug` together with `generate_static_url`; `url_slug` starting with `c-` | no (error) | V19, V20 |
| P32 | `delete --name X` deletes every app named X across projects/branches | **yes** (destructive) | code-ground-truth §10 |
| P33 | Update in progress: redeploy fails. Reaching for `--force-upgrade` overrides a colleague's rollout | no (error) | code-ground-truth §10 |
| P34 | Slow model load (vLLM) outruns the default 600 s readiness | deploy "fails", but the app is healthy | tutorial 9 README |
| P35 | Name with uppercase or underscores | no (error) | V11 |
| P36 | `port: "8000"` quoted | no (error) | V10 |
| P37 | `persistence: postgres` misspelled: no DB, and the app fails connecting to `localhost:5432` | **yes** (validates) | P01; deep-dive line 277 |
| P38 | Assuming the CLI ties to Metaflow `@project`: apps deployed with `--project/--branch` aren't found by `info`/`logs --name` without those flags | **yes** | code-ground-truth §10 |

## Evidence gaps

There's no user-report corpus. Frequencies are unknown. Ranking uses severity × silence ×
how often the official docs themselves make the mistake (P01, P13, P22-P25 and P37 appear
in docs or tutorials).
