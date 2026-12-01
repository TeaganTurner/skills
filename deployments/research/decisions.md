# Decision log: `outerbounds-deployments` skill

Dated record of decisions that shape the skill, the process, and the evals. Newest last.

**Who decided:**
- **User**: Teagan chose explicitly (an answer to a question, or an instruction).
- **Agent → User**: the agent proposed it and the user accepted.
- **Agent**: the agent decided within delegated scope and the user hasn't reviewed it yet.

Each entry lists the decision, options considered, why, what influenced it, the evidence,
and who decided.

---

### D01 · 2026-12-01 · "Deployments" means Outerbounds app Deployments
- **Decision:** the skill covers inference services and apps launched with
  `outerbounds app deploy`, not Metaflow flow deployment to schedulers.
- **Options considered:** (a) app Deployments; (b) both, apps first; (c) flow deployment
  to Argo/schedulers.
- **Why:** the chosen source (inference-examples) defines "Deployment" as an inference
  service. Flow scheduling is a separate surface.
- **Influenced by:** the inference-examples README; the root README row contradicted it.
- **Evidence:** https://github.com/outerbounds/inference-examples README ("each inference
  service is called a 'Deployment'").
- **Who:** Agent → User.

### D02 · 2026-12-01 · Skill name `outerbounds-deployments`, workspace `deployments/`
- **Decision:** publish to `skills/outerbounds-deployments/` (frontmatter
  `name: outerbounds-deployments`). Keep all build work in `deployments/`.
- **Options considered:** keep `skills/deployments/`; rename to `outerbounds-deployments`.
- **Why:** a bare `deployments` competes with Kubernetes, Vercel and other deployments,
  which hurts triggering and the negative prompts. In the Agent Skills format, `name` must
  match the folder name.
- **Influenced by:** the user's request for `skills/deployments/`; Agent Skills naming rules.
- **Evidence:** n/a.
- **Who:** Agent → User.

### D03 · 2026-12-01 · Ground truth: read and cite the proprietary package, never copy
- **Decision:** install the pinned `outerbounds` (and its `ob-metaflow-extensions`) into
  `deployments/.venv`. Read the source, cite paths, and quote error messages. No package or
  tutorial code goes into the skill; examples are written fresh. Code wins over docs.
- **Options considered:** read and cite; docs and runtime behavior only; wait for licensing
  confirmation from Outerbounds.
- **Why:** the CLI flags, schema and validation live in the package. The license is
  Proprietary, and inference-examples has no LICENSE file.
- **Influenced by:** PyPI metadata for `outerbounds` 0.12.56 (License: Proprietary).
- **Evidence:** https://pypi.org/pypi/outerbounds/json (checked 2026-12-01).
- **Who:** Agent → User.

### D04 · 2026-12-01 · In-depth scope
- **Decision:** in depth: the deploy CLI + config.yaml; dependencies and images; auth and
  calling endpoints; resources, GPU and scaling; secrets, env and Metaflow access. Brief
  only: framework recipes and observability integrations.
- **Options considered:** the seven topic areas proposed from README, configuration.md and
  the tutorials.
- **Why:** these are the decisions every Deployment requires, and where silent
  misconfiguration happens.
- **Influenced by:** inference-examples `configuration.md` and tutorials 0-9. May be revised
  after the user's two markdown files are read (Phase 1 stop).
- **Evidence:** n/a.
- **Who:** User (picked the 5 recommended areas).

### D05 · 2026-12-01 · Verification: local + static, live spot-checks by the user
- **Decision:** examples run locally (serve on the port, probe it). Configs and deploy
  commands are validated statically against the pinned package. The user manually deploys
  2-3 examples and supplies the logs. No automated platform access.
- **Options considered:** local + static + live spot-checks; local + static only; full
  live verification.
- **Why:** it gives some real-platform evidence without letting automation spend money or
  touch credentials.
- **Influenced by:** no platform credentials for automated use.
- **Evidence:** n/a. Feasibility of static validation is confirmed in Phase 1 (plan Task 10).
- **Who:** Agent → User.

### D06 · 2026-12-01 · Eval artifact contract: write files, deploy blocked
- **Decision:** prompts ask for app code plus `config.yaml` and/or `deploy.sh` and client
  code. A deny-list blocks `outerbounds app deploy|delete` and `outerbounds configure`.
  Automated checks: config_schema, deploy_cmd, local_serve, client_auth,
  no_plaintext_secret; then an LLM judge.
- **Options considered:** files + deny-list; the same plus a fake `outerbounds` CLI shim;
  judge only.
- **Why:** deterministic checks against the real parser and schema, with no shim to drift
  from the real CLI.
- **Influenced by:** the metaflow-flows lesson that automated checks plus golden/trap
  validation make grading trustworthy.
- **Evidence:** n/a.
- **Who:** Agent → User.

### D07 · 2026-12-01 · Shared scripts must support workspace ≠ skill name
- **Decision:** `run_evals.skill_paths` gains an optional workspace (a flag or mapping) that
  defaults to the skill name. metaflow-flows behavior must not change (`--validate` and
  `verify_examples` output unchanged).
- **Options considered:** rename the workspace to `outerbounds-deployments/`; generalize
  the scripts.
- **Why:** the user asked for the workspace to be `deployments/`, and D02 renamed the skill.
- **Influenced by:** `scripts/run_evals.py` `skill_paths()` (project = `ROOT/<skill>`).
- **Evidence:** `scripts/run_evals.py:66-72`.
- **Who:** Agent (follows from D02; review at Phase 4).

### D08 · 2026-12-01 · Separate sandbox and pluggable checks for this skill
- **Decision:** use the eval sandbox `$TMPDIR/ob-deploy-sandbox` with a PyPI `outerbounds`
  venv. Grader check types are selected per skill.
- **Options considered:** reuse `mf-skill-sandbox`; a separate sandbox.
- **Why:** different packages, and keeps metaflow-flows rounds reproducible.
- **Influenced by:** `scripts/run_evals.py:59` (SANDBOX is metaflow-specific).
- **Evidence:** n/a.
- **Who:** Agent (review at Phase 5).

### D09 · 2026-12-01 · User-supplied markdown sources are untracked; record hashes
- **Decision:** the two markdown files go in `deployments/sources/` (gitignored by
  `/*/sources/`). Record their names and sha256 hashes in `research/notes/environment.md`.
- **Options considered:** keep them gitignored with hashes recorded; commit them elsewhere.
- **Why:** follows the existing rule that sources are never committed.
- **Influenced by:** `.gitignore`.
- **Evidence:** `.gitignore` line `/*/sources/`.
- **Who:** Agent (the user may prefer committing them).
- **Update 2026-12-01:** the user added `Deployments CLI Reference Markdown` and
  `Deployments deep dive markdown` (no `.md` extension). Hashes are in `environment.md`.

### D10 · 2026-12-01 · Models, reps, eval set and pass bar
- **Decision:**
  - Agents: Haiku 5.5 and Sonnet 5.5. Judge: Opus 5.5.
  - Variants: skill / baseline / diagnostic, 5 reps each.
  - One frozen set: about 10 silent-failure tasks + 4 negatives + 3 held-out.
  - Pass bar: 100% automated checks, rubric ≥ 90%, skill beats baseline, trigger accuracy
    ≥ 90%, and two consecutive passing rounds.
- **Options considered:** carry over as stated; Haiku-only rounds; a different bar.
- **Why:** comparable with metaflow-flows. Silent-failure prompts from the start because
  standard tasks didn't discriminate on strong models.
- **Influenced by:** metaflow-flows plan, eval rule 6.
- **Evidence:** n/a.
- **Who:** Agent → User.

### D11 · 2026-12-01 · User-supplied docs: scope candidates and early conflicts to resolve in Gather
- **Decision:** treat the two user-supplied pages (`inference-cli-reference`,
  `inference-deep-dive`) as primary docs, alongside inference-examples. List their extra
  options as scope candidates, and log the conflicts below for Gather to settle against
  the code. **Nothing gets decided from docs alone (code wins, D03).**
- **Scope candidates (decided at the Phase 1 stop):**
  - `BrowserAndApi` auth
  - `resources.shared_memory`
  - multi-step `commands`
  - `generate_static_url` / `url_slug`
  - `persistence: postgres`
  - `OBP_AWS_DEPLOYMENT_IDENTITY`
  - the compute pool "Inference deployments" routing setting
  - `app_type`, `tags`, `description`
- **Early conflicts (first look at the pinned `config_schema.yaml`; to verify in Gather):**

  | Topic | inference-examples `configuration.md` | User docs | Schema (`ob-metaflow-extensions` 1.6.37) |
  | --- | --- | --- | --- |
  | Both-modes auth | not mentioned | `BrowserAndAPI` | enum `BrowserAndApi` (`config_schema.yaml:148-151`); case sensitivity unverified |
  | Package paths | `package.src_path`, `--package-src-path` | `package.src_paths` (list), repeatable flag | `src_paths` (`config_schema.yaml:273`) |
  | Compute pools flag | comma-separated | repeatable | to check |
  | `--pypi` format | `<name>=<version>` | `package==version` | to check |
  | Deps via CLI | "CLI override allowed: No" | documented as CLI flags | to check (`mutation_behavior`, `cli_option`) |
  | Persistence key | not mentioned | `peristence: postgres` (typo) | `persistence`, `--persistence` (`config_schema.yaml:399-409`) |
  | URL controls | not mentioned | `generate_static_url`, `url_slug` (independent) | mutually exclusive (`config_schema.yaml:364-366, 442-444`) |
  | Undocumented fields | n/a | n/a | `suspend`, `skip_code_package`, `capsule_type`, `proxy`, `url_slug_prefix/suffix`, `project`, `branch`, `models`, `data`, `auth.public` |

- **Missing source:** both pages link to `inference-configs.md` (the config-file page), which
  wasn't supplied. Ask the user for it, or rely on the schema.
- **Options considered:** n/a (recording only).
- **Why:** several conflicts are silent-failure eval candidates (for example a wrong auth
  enum spelling, or `src_path` vs `src_paths`).
- **Influenced by:** the user-supplied docs; `config_schema.yaml`.
- **Evidence:** `deployments/sources/Deployments CLI Reference Markdown` lines 60-72,
  267-276; `deployments/sources/Deployments deep dive markdown` lines 110-118, 249-277;
  `inference-examples/configuration.md`; schema line refs above.
- **Who:** Agent (scope choices are the user's, at the Phase 1 stop).

### D12 · 2026-12-01 · `outerbounds app …` needs a Metaflow config even for `--help`
- **Decision:** don't plan on the real CLI entry point for offline parsing. Gather (plan
  Task 10) picks one of:
  - validate the config against `config_schema.yaml` / `validations.py` directly
  - build the deploy command from `config/cli_generator.py` without the `app` group callback
  - a dummy `config.json` in the sandbox `METAFLOW_HOME`, if no network is needed
- **Options considered:** the three above.
- **Why:** with an empty `METAFLOW_HOME`, `outerbounds app deploy --help` raises
  `Unable to locate metaflow config at '<dir>/config.json')`.
- **Influenced by:** the Phase 0 smoke test.
- **Evidence:** `outerbounds/apps/__init__.py:181` (`resolve_perimeter_and_api_server`),
  `outerbounds/utils/metaflowconfig.py:70`; `research/notes/environment.md` smoke-test table.
- **Who:** Agent (review at the Phase 1 stop).

### D13 · 2026-12-01 · Plan approved; no further docs sources
- **Decision:** the plan is approved and Phase 0 is closed. Gather proceeds with the sources
  on hand: inference-examples, the two user-supplied docs pages, and the pinned package
  code. The unsupplied `inference-configs.md` page isn't pursued. `config_schema.yaml`
  (code) stands in for it.
- **Options considered:** wait for `inference-configs.md`; proceed without it.
- **Why:** the user judged the existing docs sufficient ("we have most of the source
  documentation"). The schema is the ground truth for config fields anyway (D03).
- **Influenced by:** the user's instruction of 2026-12-01.
- **Evidence:** n/a.
- **Who:** User.

### D14 · 2026-12-01 · Offline validation hooks for verify and grading (resolves D12)
- **Decision:** verification and graders use the pinned package in-process, with no
  network:
  1. `config_schema` check: `AppConfig.from_file(path)` → `.commit()`. `secrets` is removed
     before commit because secret validation does a network fetch; secret names are checked
     separately against the prompt.
  2. `deploy_cmd` check: parse argv with the real click command,
     `outerbounds.apps.cli.deploy.make_context("deploy", argv)` (the callback is never
     invoked). Then `parse_cli_commands`, then `from_file` + `update_from_cli_options` (or
     `from_cli`), then `commit`. This reproduces the CLI's parse, merge and validate
     exactly.
  3. Re-implement the CLI-only pre-flight checks as grader checks, citing their lines:
     no command without `--no-deps`; `--skip-code-package` requires `--no-deps`;
     project/branch pairing (`outerbounds/apps/cli.py:470-488, 651-660`).
  4. `package_contents` check: `CodePackager.default_package_create([paths], suffixes, {})`
     gives the exact tarball members, so graders can assert that model/config files ship.
  5. The process env always has an empty `METAFLOW_HOME`, `METAFLOW_PROFILE` and
     `OBP_CONFIG_DIR` unset, and `__REMOTE_CONFIG_HAS_BEEN_RESOLVED__='{}'` set before
     import.
- **Options considered:** the D12 options (schema-only validation; cli_generator command;
  dummy `config.json`). `make_context` on the real command beats them all: it is the real
  parser with zero network.
- **Why:** all of these were demonstrated offline (verify-log V02, V03; probes in
  `research/probes/`).
- **Influenced by:** the explore-agent reading of `config/`, `app_config.py` and
  `outerbounds/apps/cli.py`, confirmed by running.
- **Evidence:** `research/notes/verify-2026-12-01-probe_*.txt`; code-ground-truth §14.
- **Who:** Agent (review at the Phase 1 stop).

### D15 · 2026-12-01 · Docs vs code conflicts resolved in favour of code
- **Decision:** the skill follows the code (verify-log V04-V38). The main corrections to
  the docs:
  - spell it `BrowserAndApi`
  - YAML tags are dicts; `--tag k=v` on the CLI
  - `--compute-pools` is repeated, not comma-separated
  - `--package-suffixes` is comma-separated and replaces the defaults
  - there are no `--pypi`/`--conda` flags; dependency lists live in the config file
  - `package.src_paths`, not `src_path`
  - memory and disk need binary units (bare numbers mean MiB)
  - `no_deps` doesn't require `image`
  - `url_slug` and `generate_static_url` are exclusive
  - `--` and config `commands` can't both be given
- **Options considered:** follow the docs; follow the code; mention both.
- **Why:** code is ground truth (D03), and each conflict was reproduced offline.
- **Influenced by:** verify-log.
- **Evidence:** verify-log V04-V38.
- **Who:** Agent (follows from D03).

### D16 · 2026-12-01 · Draft verifier: deployment modes added to the shared verifier
- **Decision:** `scripts/verify_examples.py` delegates example *folders* (those with a
  `.sh` carrying `# verify:` headers) to the new `scripts/verify_deployments.py`. The
  modes:
  - `config`: the package's own validator, plus an unknown-key check against
    `config_schema.yaml`, because the platform silently ignores unknown keys
  - `deploy`: real click parse, merge and validate, plus the CLI-only checks (D14)
  - `serve`: build the real code package, extract it, run `commands` under
    `set -eEuo pipefail`, probe the port, require a wildcard bind
  - `client`: against a mock endpoint requiring `x-api-key`, in env mode, config mode, and
    a no-token mode that must fail without sending a request
  - `flow`: a local Metaflow run against the mock
  - `api`: the signature exists in the pinned package
  - `expect` and `ships`/`not-ships` on the merged config and package contents
  - with `--docs`: every YAML, CLI and Python snippet in the markdown

  Flow-only skills are unaffected.
- **Options considered:** a separate per-skill verifier; extend the shared one (plan
  Task 15).
- **Why:** the plan says to extend the shared verifier, and one command per skill matches
  PROCESS Phase 3.
- **Evidence:**
  - `research/notes/verify-2026-12-01-draft.txt`: 62 checked, 0 failed.
  - `research/notes/verify-2026-12-01-verifier-traps.txt`: 12 mutated examples and
    snippets are all caught, so the checks can fail.
  - `research/notes/verify-2026-12-01-metaflow-flows-regression.txt`: identical
    status/name/mode to `metaflow-flows/research/notes/verify-2026-12-01-refine2.txt`.
- **Who:** Agent (follows the plan; review at the draft stop).

### D17 · 2026-12-01 · Scope decisions at the Phase 1 stop
- **Decision:**
  - UI + API on one app (`BrowserAndApi`): in depth, inside auth and endpoints.
  - Stable URLs: brief.
  - Postgres: brief, marked unverified.
  - Project/branch: brief, with a hand-off note to a future Outerbounds projects skill.
  - AWS role override (`OBP_AWS_DEPLOYMENT_IDENTITY`): left out.
  - `AppDeployer` / `@app_deploy`: a brief reference with one verified example
    (`examples/call-from-flow/`).
- **Options considered:** in depth / brief / drop, for each topic (task-inventory decisions
  1-2).
- **Why:** the user's choice, following the agent's recommendation.
- **Evidence:** user message, 2026-12-01.
- **Who:** User.

### D18 · 2026-12-01 · No live spot-checks and no eval rounds for this draft
- **Decision:** plan Task 17 (live spot-checks) and Phases 4-8 (eval design, harness,
  rounds) are deferred. The skill is published as a **draft, unevaluated**. Unverified
  items are marked in the skill and listed in `deployments/README.md`.
- **Options considered:** n/a (user instruction).
- **Why:** user instruction.
- **Evidence:** user message, 2026-12-01.
- **Who:** User.

### D19 · 2026-12-01 · Skill folder stays `skills/outerbounds-deployments/`
- **Decision:** the draft is written to `skills/outerbounds-deployments/` per D02 and the
  approved plan, although the drafting instruction said `skills/deployments/SKILL.md`.
- **Options considered:** follow D02 and the plan; rename to `skills/deployments/` (the
  frontmatter `name` would change to `deployments`).
- **Why:** D02 was user-approved, and the instruction said "following the plan". A
  rename is a one-line `git mv` plus the frontmatter, if the user prefers.
- **Evidence:** D02; plan Decision 2.
- **Who:** Agent (flagged to the user for confirmation).

### D20 · 2026-12-01 · Handoff hygiene, privacy and internal-content review
- **Decision:**
  - `.gitignore` now also covers root `/sources/`, `venv/`, `.ob_apps/` and `*.pyc`.
  - Tracked files were scanned for personal data and secrets. No secrets were found: no
    API keys, tokens or private keys. Personal paths and the Kilo account email existed
    only in `metaflow-flows/` results and logs, and were redacted there
    (metaflow-flows D51).
  - The two user-supplied docs pages were confirmed **public** on docs.outerbounds.com
    (`/outerbounds/inference-deep-dive/`, `/outerbounds/inference-cli-reference/`,
    fetched 2026-12-01).
- **Flagged for Outerbounds review before publishing:**
  1. `research/notes/code-ground-truth.md` and `verify-log.md` cite file:line in the
     proprietary `outerbounds`/`ob-metaflow-extensions` packages, quote their error
     messages, and list bugs in them.
  2. The verifier and probes depend on undocumented internals:
     `__REMOTE_CONFIG_HAS_BEEN_RESOLVED__`, `APPS_CLI_LOADING_IN_OUTERBOUNDS`, private
     `_marshal_environment_variables`, `deploy.make_context`, and
     `CodePackager.default_package_create`.
  3. `references/troubleshooting.md` mentions the undocumented `OUTERBOUNDS_CAPSULE_DEBUG`.
  4. inference-examples contains internal identifiers (dev hosts, bucket names, personal
     secret and pool names). None were copied into tracked files. Only the public commit
     message "outerbounds/utkarsh/voice" appears, in `environment.md`.
  5. Git history (commit author emails) can't be redacted without rewriting history.
- **Options considered:** redact; leave as is; rewrite history (not done).
- **Why:** the repo is about to be pushed to a public fork.
- **Evidence:** scan commands and counts in the handoff summary; per-file redaction counts
  in metaflow-flows D51.
- **Who:** User (requested the scan); Agent (findings).

### D21 · 2026-12-01 · Handoff decisions: citations, debug line, PR, history rewrite
- **Decision:**
  - Removed the undocumented `OUTERBOUNDS_CAPSULE_DEBUG` from
    `references/troubleshooting.md`.
  - Package citations are limited to file paths (with line numbers), option names and short
    error strings. Long quoted messages in `code-ground-truth.md` and the skill were cut to
    a short prefix with `…`. The probes and the verifier now print package errors truncated
    to about 90 characters, and the saved probe outputs were regenerated.
  - One combined draft PR from `deployments` into `outerbounds/skills` `main`. Its
    description is in `research/pr-description.md`, written in the style of recent
    Anaconda PRs (Problem / Change / Tests / Notes).
  - `outerbounds/skills` is **public** (`gh repo view`, 2026-12-01).
  - The unpushed branches `metaflow-workflows` and `deployments` were rewritten with
    `git filter-repo`, applying the same replacements as metaflow-flows D51 plus a
    mailmap of the author email to the GitHub noreply address. `origin/main` is
    untouched. A pre-rewrite bundle is kept outside the repo.
  - The eval sandboxes were archived without their venvs to the home folder, then deleted.
    The local `Test` branch was deleted; `metaflow-skill` was kept locally.
- **Options considered:** the alternatives offered in the handoff questions.
- **Why:** user decisions.
- **Evidence:** handoff summary.
- **Who:** User.
