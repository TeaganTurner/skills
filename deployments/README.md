# `deployments/`: build and eval workspace for `outerbounds-deployments`

Everything used to build and evaluate the skill at
[`skills/outerbounds-deployments/`](../skills/outerbounds-deployments/). Nothing here is
published.

The skill teaches coding agents to create, configure, update and call **Outerbounds
Deployments**: apps and inference services launched with `outerbounds app deploy`. It does
not cover Metaflow flow deployment to schedulers (see `plan.md`, Terminology).

## Status: DRAFT, UNEVALUATED

| Phase | State |
| --- | --- |
| 0 Setup | Done (D01-D13) |
| 1 Gather | Done: `research/task-inventory.md`, `research/notes/` |
| 2 Draft | Done: `SKILL.md`, 9 references, 7 example folders |
| 3 Verify | Done offline: 62 checks, 0 failed (`research/notes/verify-2026-12-01-draft.txt`). Live spot-checks **not done** (D18). |
| 4-8 Evals | **Not started** (D18). No eval prompts, rubric, harness or rounds exist. |

Pinned to **`outerbounds==0.12.56`** (`ob-metaflow-extensions==1.6.37`,
`ob-metaflow==2.19.39.2`).

## Where to start

| If you want to… | Read |
| --- | --- |
| Use or review the skill | [`../skills/outerbounds-deployments/SKILL.md`](../skills/outerbounds-deployments/SKILL.md), then its examples |
| Know what it can't do yet | "Known limitations" below |
| See why it says what it says (code vs docs) | [`research/notes/code-ground-truth.md`](research/notes/code-ground-truth.md), [`research/notes/verify-log.md`](research/notes/verify-log.md) |
| See the plan, eval rules and what's left (Phases 4-8) | [`plan.md`](plan.md) |
| Understand decisions | [`research/decisions.md`](research/decisions.md) (D01-D21) |
| Pick up evals next | [`research/task-inventory.md`](research/task-inventory.md) ("Proposed eval themes") and [`research/notes/pitfalls.md`](research/notes/pitfalls.md) |

## Known limitations

1. **No evals have been run.** There's no evidence yet that the skill improves agent
   output, that agents load it when they should (triggering), or that it doesn't fire on
   other deployment tools.
2. **No live verification.** Nothing was deployed to a real Outerbounds platform. All
   verification is offline against the pinned package (what's checked is under "How it was
   verified"). These items come from docs, tutorials or code reading only, and are marked
   unverified in the skill:
   - the `ui-`/`api-` URL prefixes, and the two URLs of `BrowserAndApi`
   - how secret keys appear as environment variables in the container
   - whether a deployed app automatically gets Metaflow credentials (Client API access)
   - everything about `persistence: postgres` beyond the config key (host, user,
     password, durability)
   - `internal_url` needing no auth from inside the cluster
   - that a `127.0.0.1` bind or a port mismatch produces the readiness timeout; the
     symptom is inferred from client code
   - redeploy-as-upsert semantics, `--force-upgrade` effects, and readiness timing
   - the `pypi`/`conda` version-string semantics (exact version vs `""`), which are
     resolved by Fast Bakery server-side
   - framework start commands in `references/recipes.md` other than FastAPI/uvicorn,
     Flask and Streamlit (gunicorn, Gradio, vLLM, OpenWebUI, MLflow flags) and the
     observability patterns
3. **The vLLM example can't be served locally** (needs a GPU and the vLLM image). Its
   config, deploy command and client are verified; the server isn't.
4. **`AppDeployer` and `@app_deploy` are covered briefly.** `AppDeployer.list_deployments`
   needs a live platform; only its signature was checked. Deploying from Python is out of
   scope.
5. **Left out:** the AWS role override (`OBP_AWS_DEPLOYMENT_IDENTITY`, D17), Proxy
   capsules, `url_slug_prefix/suffix`, `models`/`data` (experimental).
6. **Project/branch is brief** and hands off to a future Outerbounds projects skill (D17).
7. **Version drift:** the CLI is proprietary and moves quickly (0.12.x). Several facts are
   version-specific bugs or quirks, for example `--package-src-path .` mangling filenames
   and `requires-python` being ignored. Re-run the verifier after any upgrade.
8. **The skill is published as `skills/outerbounds-deployments/`** (D02, D19), not
   `skills/deployments/`.

## How to rerun its checks (offline)

Build the environment first ("Rebuild the local environment" below), then run from the
repo root:

```bash
# 1. Examples + docs (expect 62 checked, 0 failed;
#    latest saved output: research/notes/verify-2026-12-01-handoff.txt)
deployments/.venv/bin/python scripts/verify_examples.py --skill outerbounds-deployments --docs

# 2. Negative controls: the checks must catch 12 deliberately broken copies
#    (latest saved output: research/notes/verify-2026-12-01-handoff-traps.txt)
deployments/.venv/bin/python deployments/research/probes/probe_verifier_traps.py

# 3. Phase 1 claim probes (writes research/notes/verify-<date>-probe_*.txt)
deployments/research/probes/run_all.sh
```

The serve checks use local ports 8000 and 8501; stop anything listening there first.

**Per example folder** (`skills/outerbounds-deployments/examples/*/`), headers in its
`.sh`:
- config validated by the package's own validator, with unknown keys flagged
- every `outerbounds app` command parsed by the real CLI, merged and validated
- the real code package built and extracted, `commands` run from it, the port probed, and
  a `0.0.0.0` bind required
- clients run against a mock endpoint that requires `x-api-key`, in Kubernetes-style env
  mode, config-file mode, and a no-token mode that must fail
- the flow example run locally
- expectations on the merged config

**Docs:** every YAML, CLI and Python snippet in `SKILL.md` and `references/` is validated,
compiled, or matched verbatim against an example.

Secrets are stripped before validation (their check needs the network). No credentials and
no network access were used.

## Files

### Published skill (what users install)

```
skills/outerbounds-deployments/
  SKILL.md
  references/  auth-and-endpoints.md  cli-and-config.md  dependencies-and-packaging.md
               programmatic.md  recipes.md  resources-and-scaling.md
               secrets-env-metaflow.md  troubleshooting.md  urls-persistence-projects.md
  examples/    call-from-flow/  cli-flask/  fastapi-endpoint/  multi-step-with-data/
               streamlit-dashboard/  ui-and-api/  vllm-gpu/
```

### What each example ships when deployed

This is the code package built by the pinned packager, from
`research/notes/verify-2026-12-01-draft.txt`:

| Example | Files in the code package |
| --- | --- |
| cli-flask | `app.py requirements.txt` |
| fastapi-endpoint | `client.py config.yaml main.py requirements.txt` |
| multi-step-with-data | `data/prices.csv prepare.py queries/top_items.sql requirements.txt serve.py` (custom `package.suffixes`; `config.yaml` deliberately not shipped) |
| streamlit-dashboard | `app.py config.yaml` |
| ui-and-api | `client.py config.yaml main.py requirements.txt` |
| vllm-gpu | `client.py config.yaml` (the server comes from the vLLM image) |
| call-from-flow | n/a (a flow, not a deployment) |

### Workspace (not published)

| Path | What |
| --- | --- |
| `plan.md` | goal, scope, eval rules, Process adaptations, task list |
| `research/decisions.md` | dated decision log (D01-D21) |
| `research/task-inventory.md` | 27 user tasks with priority, pitfalls, evidence, eval candidates |
| `research/notes/` | environment, docs map, code ground truth, pitfalls, verify log and outputs |
| `research/probes/` | offline probe scripts (Phase 1 claims; verifier negative controls) |
| `sources/` | inference-examples clone and the two user-supplied docs pages (gitignored) |
| `.venv/` | verification env (gitignored) |
| `evals/` | empty: no evals yet |

Shared tooling changed for this skill: `scripts/verify_deployments.py` (new) and a hook in
`scripts/verify_examples.py`. `metaflow-flows` verification is unchanged
(`research/notes/verify-2026-12-01-metaflow-flows-regression.txt`).

## Rebuild the local environment

```bash
git clone https://github.com/outerbounds/inference-examples deployments/sources/inference-examples
git -C deployments/sources/inference-examples checkout b653c456d34a25e5cdd6f466ecfb8334160a99bd
uv venv deployments/.venv --python 3.12
uv pip install --python deployments/.venv/bin/python "outerbounds==0.12.56" \
  fastapi uvicorn streamlit requests pyyaml flask==3.0.2 Werkzeug==3.0.1
```

The two user-supplied docs pages in `sources/` aren't in git. Check their sha256 against
`research/notes/environment.md`.
