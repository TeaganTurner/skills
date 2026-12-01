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
