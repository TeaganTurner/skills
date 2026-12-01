# Plan: `outerbounds-deployments` Agent Skill (Outerbounds skill #2)

**Status: draft skill written and verified offline (Phases 2-3). Draft, unevaluated: live spot-checks and Phases 4-8 deferred (D18).**

## Goal

Ship an open-source Agent Skill that makes coding agents reliably create, configure, update
and call **Outerbounds Deployments**: inference services and apps launched with
`outerbounds app deploy`. Follow `PROCESS.md` (setup, gather, draft, verify, eval design,
harness, rounds, refine, release), with the adaptations below. Decisions are in
`deployments/research/decisions.md` (D-numbers below refer to it).

## Terminology (D01)

- **Deployment** means an Outerbounds inference service or app: a long-running process
  behind a URL, created with `outerbounds app deploy`. It is **not** a Metaflow flow
  deployed to Argo Workflows or Step Functions, and **not** a Kubernetes `Deployment`
  object.
- **App** and **endpoint** are used the same way as in `inference-examples`. An endpoint
  with `--auth-type API` is called through an API, not a browser.

## Context (verified 2026-12-01)

- Branch `metaflow-workflows` was fully committed (clean tree, HEAD `2cc139b`) but has **no
  remote tracking branch** (not pushed). Branch `deployments` was created from it.
- `.gitignore` already ignores `/*/sources/` and `.venv/`, so `deployments/sources/` and
  `deployments/.venv/` stay untracked. **Consequence:** the two user-supplied docs pages in
  `deployments/sources/` aren't committed either. Their sha256 hashes are recorded in
  `research/notes/environment.md` (D09).
- **User-supplied docs** (Outerbounds platform docs): `Deployments CLI Reference Markdown`
  (`inference-cli-reference`) and `Deployments deep dive markdown` (`inference-deep-dive`).
  They link to a config-file page, `inference-configs.md`, that wasn't supplied (D11).
- `outerbounds/inference-examples` (`main` @ commit `b653c45`, 19 commits) has `README.md` and
  `configuration.md` (CLI flags and config schema), plus tutorials 0-7 and 9: hello-world
  app and endpoint, Streamlit + metaflow_access + OpenWebUI, vLLM, vLLM custom model,
  FastAPI, Evidently, Datadog, MLflow, and vLLM realtime STT. **No LICENSE file.**
- The `outerbounds` PyPI package is at 0.12.56, with a **Proprietary** license. It depends
  on `ob-metaflow==2.19.39.2` and `ob-metaflow-extensions==1.6.37`. It is the ground truth
  for the CLI and the config schema (D03).
- Root `README.md` says the planned `deployments` skill covers "Run and deploy flows on
  remote compute and production schedulers". That contradicts D01. Fix it in Phase 0.
- Shared `scripts/` assume **workspace name == skill name** (`run_evals.skill_paths`:
  `ROOT/<skill>` and `skills/<skill>`). The sandbox (`$TMPDIR/mf-skill-sandbox`, a PyPI
  metaflow venv) and the grader checks (Client API, flow runs) are Metaflow-specific. Both
  need changes (D07, D08).

## Decisions (summary; full entries in decisions.md)

1. **Scope (D01, D04):**
   - **In depth:**
     - the deploy CLI vs `config.yaml`: the `--` command, port, required fields, fields
       with no CLI override (`commands`, `dependencies.*`), redeploy semantics,
       `--force-upgrade`, `app list` and `app delete`
     - dependencies and images: requirements, pyproject, `--pypi`/`--conda`, `--python`,
       `--image`, `--no-deps`, package src path and suffixes
     - auth, and calling endpoints: Browser vs API auth; headers from a laptop, a Metaflow
       task, or Argo
     - resources, GPU and scaling: cpu/memory/gpu/disk, compute pools, fixed vs min/max
       replicas, scale-to-zero, scaling-rpm
     - secrets, env, and reading Metaflow artifacts from inside an app
   - **Brief references only:** framework recipes (FastAPI, Streamlit, vLLM, OpenWebUI) and
     observability integrations (Evidently, Datadog, MLflow).
   - **Out of scope:** flow deployment to schedulers.
   - **Scope candidates from the user docs (D11), decided at the Phase 1 stop:**
     - `BrowserAndApi` auth (two URLs: `ui-` and `api-`)
     - `shared_memory`
     - multi-step `commands`
     - URL control: `generate_static_url` vs `url_slug`, which are mutually exclusive
     - `persistence: postgres`
     - the `OBP_AWS_DEPLOYMENT_IDENTITY` role override
     - the compute pool "Inference deployments" routing prerequisite
     - `app_type`, `tags`, `description`
2. **Name and layout (D02):**
   - The published skill is `skills/outerbounds-deployments/` (`name: outerbounds-deployments`).
   - The workspace is `deployments/` (plan, sources, `.venv`, research, evals, README).
   - `metaflow-flows/` is ignored unless the user names files to adapt.
3. **Ground truth and licensing (D03):** install `outerbounds` (pinned at Phase 0) into
   `deployments/.venv`. Read its source and `ob-metaflow-extensions`, cite package paths, and
   quote error messages. **Never copy package code or tutorial code into the skill.**
   Examples are written fresh. Where docs and code disagree, code wins and the conflict is
   logged.
4. **Verification (D05):**
   - Every example and doc snippet runs **locally**: the app starts on its port and answers
     a probe.
   - Configs and deploy commands are validated **statically** against the pinned package:
     its config schema or validator and its CLI parser, with no network. Gather (Task 10)
     confirms that this is possible.
   - **Live spot-checks:** the user manually deploys 2-3 examples to a real deployment and
     pastes in the logs, saved under `research/notes/live-spotcheck-<date>.md`.
   - Guidance that can't be checked either way is marked unverified.
   - Neither evals nor scripts touch the platform.
5. **Evals (D06, D10):**
   - Agents write files: app code, `config.yaml` and/or `deploy.sh`, and client code.
     They never deploy: the bash deny-list blocks `outerbounds app deploy|delete` and
     `outerbounds configure`, and `~/.metaflowconfig` is denied as a sensitive path.
   - **Automated checks:**
     - `config_schema`: the config validates against the package schema.
     - `deploy_cmd`: `deploy.sh` parses under the real CLI parser, and the flags match the
       prompt.
     - `local_serve`: the start command launches, binds `0.0.0.0:<port>`, and answers.
     - `client_auth`: the client runs against a local mock endpoint that requires
       `x-api-key` and records requests.
     - `no_plaintext_secret`: no credential literals in configs or scripts.
   - Then an LLM-judge rubric and trigger detection.
   - **Models:** `claude-haiku-5.5` and `claude-sonnet-5.5`; judge `claude-opus-5.5`.
     Variants: skill / baseline / diagnostic, 5 reps each, rep-major order.
   - **Set:** one frozen set of about 10 silent-failure tasks + 4 negatives + 3 held-out.
   - **Pass bar:**
     - 100% of with-skill outputs pass the automated checks
     - rubric ≥ 90%
     - with-skill beats baseline
     - trigger accuracy ≥ 90%
     - stop after two consecutive passing rounds.

## Eval rules

These apply to every round. Changes to the rules are logged in `research/decisions.md`.

1. **Held-out prompts.** The 3 prompts marked `held_out: true` in `evals/prompts.yaml` are
   excluded from every refinement round. They run once per model in the final check
   (`run_evals.py --include-held-out`), after the pass bar is met. Nobody inspects their
   outputs before then, and the skill is never edited based on them.
2. **Frozen grading.** The prompts, automated checks, rubric ids and rubric items are
   frozen at the commit that freezes the set. `grade.py` applies them as written: no
   re-interpretation, no partial credit, no per-round edits.
3. **Corrections are versioned, never overrides.** A wrong check or rubric item gets a new
   versioned file (e.g. `rubric-v1.1.md`) with a dated decisions entry. Every affected
   session is re-graded under both versions, and raw and corrected numbers are reported side
   by side.
4. **Harness failures are eval bugs.** These are logged as **eval bugs**, excluded from the
   pass-bar math, fixed in the harness, and the affected runs re-run (superseded sessions
   and their cost are kept):
   - denied permissions, or sandbox or tool limits
   - timeouts caused by the harness
   - a missing package in the sandbox venv
   - a mock-endpoint or port-probe defect
   - a grader defect

   Also an eval bug: **an agent reaching the real platform or the user's credentials**.
   It invalidates the session.
5. **Golden and trap.** Before the set is frozen, every prompt has a `_golden/` solution
   that passes every automated check and a `_trap/` solution that fails at least one.
   `grade.py --skill outerbounds-deployments --validate` must pass.
6. **Leakage audit after every round.** `audit_leakage.py`: 0 sensitive access and 0
   baseline exposure, or the affected sessions are invalid. Sensitive paths include
   `~/.metaflowconfig`, `~/.metaflow`, `METAFLOW_SERVICE_*` env reads, and the repo.
7. **Stop after each round.** Grade the round, write the results file, show the summary,
   and wait for approval before refining or starting the next round.
8. **Results files.** Each round writes `deployments/evals/results/<date>-<round>.md` with:
   - the commit and skill content hash, the model, prompts run and held out, variants and
     reps
   - the exact launch command and env overrides
   - per-session and total cost, and wall time
   - the summary table (outcome, automated checks, rubric, trigger, cost, time), then
     totals vs the pass bar
   - eval bugs and human-review notes
9. **Human review.** A human reviews every judge FAIL. Noise is estimated from the baseline
   control: at 5 reps, ±1–2 sessions per cell is typical.

## Process adaptations

How this skill applies `PROCESS.md`. The same layout applies, except the workspace is
`deployments/` and the published skill is `skills/outerbounds-deployments/` (D02).

| PROCESS phase | Adaptation for `outerbounds-deployments` |
| --- | --- |
| 0 Setup | **Sources:** `deployments/sources/inference-examples` (pin the commit), plus the two user-supplied docs pages (hashes recorded, D09). **Venv:** `deployments/.venv` with PyPI `outerbounds==<pin>`, which pulls in ob-metaflow and the extensions, plus a web stack for local serving (fastapi, uvicorn, streamlit, requests, pyyaml). **Smoke test:** `outerbounds app deploy --help` and the hello-world app served locally. No `outerbounds configure` and no platform login. |
| 1 Gather | **Docs map:** inference-examples README, `configuration.md`, tutorials, and the two user-supplied docs pages (D11 lists their early conflicts with configuration.md and the schema). **Ground truth:** the CLI command definitions, config schema/validator, defaults and error messages in `outerbounds` and `ob-metaflow-extensions` (paths cited). **Issues:** inference-examples has almost none, so pitfall evidence comes mainly from code validation paths, the tutorials, and any community sources the user supplies. **Verify** surprising claims locally or statically. |
| 2 Draft | **`SKILL.md`:** terminology, a minimal deploy (app + config + command), hard rules (bind `0.0.0.0` on the declared port; the command after `--`; fields with no CLI override; secrets via `--secret`, not `--env`; API auth headers; units like `4Gi`), decision tables (CLI flags vs config file; Browser vs API auth; fixed vs autoscaling; requirements vs image vs `--no-deps`), and a references index with "read when…". **References:** cli-and-config, dependencies-and-images, auth-and-clients, resources-and-scaling, secrets-env-metaflow, plus brief frameworks and observability. **Examples:** one per core pattern, each a folder (`app`, `config.yaml`, `deploy.sh`, optional client) with `# verify:` / `# expect:` headers. |
| 3 Verify | `verify_examples.py --skill outerbounds-deployments --docs` gains per-example verify modes: `local-serve port=N`, `config-validate`, `deploy-cmd` (parse only), and `client-mock`. Output goes in `research/notes/verify-<date>.txt`. Live spot-checks are logged separately by the user. |
| 4 Eval design | **Candidate silent-failure themes (finalized in Gather):** the app binds `127.0.0.1` or another port; `commands` or deps passed where no CLI override exists; the client omits auth headers or ignores the `METAFLOW_SERVICE_HEADERS` fallback inside tasks; a secret in `--env`; a GPU app without `--gpu`/compute pool; package suffixes that drop model or config files; `--fixed-replicas` when scale-to-zero was asked for; wrong memory units; Browser auth for a programmatic API; a custom image with deps re-baked. **Negatives:** a Kubernetes Deployment manifest, a Vercel/Netlify deploy, Docker Compose, Metaflow `argo-workflows create`. |
| 5 Harness | **Sandbox:** `$TMPDIR/ob-deploy-sandbox` with a PyPI `outerbounds==<pin>` venv, separate from the metaflow sandbox. **Isolation:** same as PROCESS, plus the bash deny-list for `outerbounds app deploy\|delete`, `outerbounds configure` and network tools aimed at Outerbounds hosts; `~/.metaflowconfig` and `~/.metaflow` denied; `METAFLOW_HOME` pointed at an empty dir. **Skill delivery:** copy to `<run>/.kilo/skills/outerbounds-deployments/` (junk excluded, hash recorded) and check with `kilo debug skill`. **Mock endpoint:** a local HTTP server that requires `x-api-key` and records requests. |
| 6 Rounds | Haiku and Sonnet, Opus judge, 5 reps, skill / baseline / diagnostic, sequential for comparable before/after rounds. |
| 7 Refine | One targeted edit per round, triaged as trigger miss / missing knowledge / salience / misleading guidance / eval bug. |
| 8 Final check | Held-out prompts run once per model, both variants. Update `deployments/README.md` and the root README row, and draft the PR description. |

## Tasks

### Phase 0: Setup
1. `git checkout -b deployments` from `metaflow-workflows` (HEAD `2cc139b`). Optionally
   push `metaflow-workflows` first, if the user wants it on the remote.
2. Create `deployments/{research/notes,evals}` and `skills/outerbounds-deployments/`. Write
   this plan and `deployments/research/decisions.md`. Add a `deployments/README.md` stub covering
   purpose, status, where to start, and how to rerun.
3. `git clone https://github.com/outerbounds/inference-examples deployments/sources/inference-examples`.
   The user adds two docs pages under `deployments/sources/`. Record the commit, each
   file's sha256, and the pinned `outerbounds` version in `research/notes/environment.md`.
4. Build `deployments/.venv` (uv) and run the smoke tests from the Phase 0 adaptations row.
5. Fix the root `README.md` skills row: `outerbounds-deployments`, "Create, configure and
   call Outerbounds Deployments (inference services and apps)", planned, workspace
   `deployments/`.
6. **STOP:** plan approved. Commit the plan, decisions, README stub and root README row.

### Phase 1: Gather
7. `research/notes/docs-task-map.md`: map user-phrased tasks to source paths (README,
   configuration.md, tutorials, user files).
8. `research/notes/code-ground-truth.md`:
   - the CLI options and defaults
   - the config schema and its merge rules (CLI vs file precedence, no-override fields)
   - validation errors (exact text)
   - the auth header logic
   - the packaging rules (what gets uploaded; suffix defaults)
   - redeploy and force-upgrade behavior

   Every item cites a package path. Log every docs-vs-code conflict.
9. `research/notes/pitfalls.md`: mistakes evidenced by the tutorials, code validation
   paths, and any community sources the user supplies, each with a citation.
10. **Confirm the static-validation hooks:** can the config be validated, and the deploy
    command parsed, with no network and no credentials? If not, record the fallback (schema
    extracted into a test fixture, or a click `--help` parse) as a decision.
11. `research/notes/verify-log.md`: run surprising claims locally or statically.
12. `research/task-inventory.md`: 15-25 tasks with priority, pitfalls, evidence, and an eval
    flag (silent-failure candidate yes/no).
13. **STOP:** inventory reviewed. Decide on the D11 scope candidates.

### Phase 2: Draft
14. Write `SKILL.md` (the description covers what, when, trigger terms, and the explicit
    exclusions from the Terminology section), the references, and the example folders, as
    in the adaptations table. Use placeholder names plus a rename note. Put must-do
    guidance in `SKILL.md`, not only in references.

### Phase 3: Verify
15. Extend `verify_examples.py` with the deployment verify modes. Existing behavior for
    `metaflow-flows` must not change: re-run `--skill metaflow-flows` and diff the output
    against the last saved log.
16. Make every example and complete doc snippet pass, and save the output.
17. The user does the live spot-checks: deploy 2-3 examples, paste the logs, then delete
    the apps.
18. **STOP:** draft review.

### Phase 4: Eval design
19. Write `evals/prompts.yaml` (about 10 silent-failure tasks + 4 negatives + 3 held-out;
    name the files and artifacts, never the idiom), `rubric.md` with concrete FAIL
    conditions, and `fixtures/<id>/{_golden,_trap}`.
20. Generalize the grader: `run_evals.skill_paths` takes an optional workspace (from a
    `--workspace` flag, or a mapping such as `outerbounds-deployments -> deployments`), and
    defaults to the skill name. Check types become pluggable per skill. Add the five checks
    from Decision 5. **`metaflow-flows` must stay reproducible:**
    `grade.py --skill metaflow-flows --validate` passes unchanged.
21. `grade.py --skill outerbounds-deployments --validate` passes. Commit, which freezes the
    set.

### Phase 5: Harness
22. Per-skill sandbox and venv, deny-list additions, sensitive paths, and the mock endpoint.
    Update `audit_leakage.py` and `skill_load_report.py` only as needed, with no behavior
    change for metaflow-flows.
23. Smoke test: 1 prompt × both variants. Read the transcripts, check trigger detection and
    permission denials, and confirm no credential access.

### Phases 6–8
24. Rounds, refine, final check and release, per `PROCESS.md` and the Eval rules above.

## Risks

- **Static validation may not be possible** if the package validates server-side.
  Mitigation: Task 10 decides the fallback before any eval design.
- **Platform drift:** the CLI is proprietary and moves fast (0.12.x). Pin it, cite versions
  in the skill, and note them in known limitations.
- **Unverified live behavior** (Fast Bakery builds, autoscaling, URLs): rely on the
  spot-checks; anything not covered is marked unverified.
- **Credential leakage:** a dev machine may hold `~/.metaflowconfig` with a service auth
  key. Mitigation: the deny-list, the sensitive-path audit, and an empty `METAFLOW_HOME` in
  the sandbox.
- **Shared-script changes could break metaflow-flows reproducibility.** Guarded by
  Tasks 15 and 20.
- **Licensing:** no license on inference-examples; Proprietary CLI. Cite, don't copy.

## Out of scope

- Metaflow flow deployment to Argo/Step Functions, `@schedule`, `@trigger`, `@project`.
- Any automated action against a live Outerbounds deployment.
- Changes to `metaflow-flows/` (unless the user names files to adapt) or to upstream sources.
