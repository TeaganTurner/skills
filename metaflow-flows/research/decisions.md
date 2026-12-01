# Decision log: `metaflow-flows` skill

Dated record of decisions that shape the skill, the process, and the evals. Newest last.
Backfilled on 2026-11-30 from `git log`, `plan.md`, `notes/verify-log.md`, and the
session transcript. **Status: awaiting user review.**

**Who decided:**
- **User**: Teagan chose explicitly (an answer to a question, or an instruction).
- **Agent → User**: the agent (Kilo) proposed it and the user accepted.
- **Agent**: the agent decided within delegated scope and the user hasn't reviewed it yet.
  These are the entries most worth checking.

Each entry lists the decision, options considered, why, what influenced it, the evidence,
and who decided.

---

### D01 · 2026-11-18 · Repo bootstrap and ignore rules
- **Decision:** create `ob-skills` (BSD-2, Outerbounds), and ignore `sources/*/`, `.venv/`,
  `.metaflow/`, `__pycache__/`, `.DS_Store`.
- **Options considered:** not recorded (this predates the agent).
- **Why:** keep cloned upstream sources and local run state out of git.
- **Influenced by:** n/a.
- **Evidence:** `c17c3ef` "Initial commit" (Ted Patrick, 2026-11-18); `6d1feb2` "chore: ignore
  source checkouts, venv, and local Metaflow data" (Teagan Turner, 2026-11-18).
- **Who:** Ted Patrick, Teagan Turner (from git log).

### D02 · 2026-11-30 · Skill scope: authoring core + light references
- **Decision:** go deep on writing flows and running and testing them locally (DAG
  patterns, Parameters, Config, artifacts, failure decorators, @pypi/@conda,
  @resources, cards, Client, Runner, resume, spin). Remote compute and production get short
  reference files only.
- **Options considered:** (a) authoring core + light refs; (b) authoring only; (c) the full
  Metaflow surface.
- **Why:** it matches what users ask agents to do most often, it can be verified locally
  without cloud credentials, and it leaves a later Outerbounds skill to cover deployment.
- **Influenced by:** the breadth of Metaflow 2.19.41 and the lack of cloud infra for
  verification.
- **Evidence:** `plan.md` decision 1.
- **Who:** Agent → User (the user picked the recommended option).

### D03 · 2026-11-30 · Portable Agent Skills format
- **Decision:** `SKILL.md` with only `name` and `description` frontmatter, plus
  `references/` and `examples/`. No harness-specific features.
- **Options considered:** portable; Claude Code only; Kilo only.
- **Why:** one source works in Claude Code, Kilo, Codex and others.
- **Influenced by:** the open-source goal.
- **Evidence:** `plan.md` decision 2.
- **Who:** Agent → User.

### D04 · 2026-11-30 · Name `metaflow-flows` and repo layout
- **Decision:** `skills/`, `research/`, `evals/`, `scripts/` and `PROCESS.md`, all committed.
- **Options considered:** as proposed; commit only the skill; a different name.
- **Why:** an auditable, reusable process for later Outerbounds skills.
- **Influenced by:** the "first of several skills" goal.
- **Evidence:** `plan.md` decision 3.
- **Who:** Agent → User.

### D05 · 2026-11-30 · Verification environment
- **Decision:** a uv `.venv` with an editable `sources/metaflow` (2.19.41). Local examples
  run end to end. `@pypi` examples run when possible and are lint-only otherwise. Remote
  snippets are lint-only.
- **Options considered:** editable local clone; the PyPI wheel; user-provided cloud infra.
- **Why:** examples match the exact code that was researched, with no credentials needed.
- **Influenced by:** no cloud stack is available.
- **Evidence:** `plan.md` decision 4; `notes/environment.md`.
- **Who:** Agent → User.

### D06 · 2026-11-30 · Eval method and pass bar
- **Decision:** about 15 task prompts plus about 4 negatives, run in fresh temp dirs with and
  without the skill. Automated checks, an LLM-judge rubric with human review of failures,
  and trigger accuracy. Pass bar: 100% of with-skill outputs run, rubric at least 90%,
  skill beats baseline, trigger at least 90%, two consecutive passing rounds.
- **Options considered:** as proposed; manual only; adjusted thresholds.
- **Why:** repeatable, and it measures whether the skill actually helps.
- **Influenced by:** the user's "test it in a fresh session and refine".
- **Evidence:** `plan.md` decision 5. The harness was originally `claude -p` (superseded by D20).
- **Who:** Agent → User.

### D07 · 2026-11-30 · Task inventory sources and review gate
- **Decision:** local docs, tests and tutorials plus read-only mining of Netflix/metaflow
  GitHub issues, with a human review gate before drafting.
- **Options considered:** local plus GitHub; local only; a user-supplied list.
- **Why:** issues show real mistakes that the docs don't.
- **Influenced by:** —
- **Evidence:** `plan.md` decision 6; `notes/github-pitfalls.md`.
- **Who:** Agent → User.

### D08 · 2026-11-30 · Code wins over docs; examples written fresh
- **Decision:** when the docs and the code disagree, the code wins and the conflict is
  logged. Examples aren't copied from the docs.
- **Options considered:** not offered as a question.
- **Why:** the docs have known gaps and bugs (`notes/docs-task-map.md` lists about 30). The
  docs repo has no LICENSE file.
- **Influenced by:** the research findings.
- **Evidence:** `plan.md` decision 7.
- **Who:** Agent. It was in the plan the user approved ("Implement the plan"), but it was
  never asked as a separate question.

### D09 · 2026-11-30 · `plan.md` at repo root
- **Decision:** keep the plan at `plan.md` in the repo root, copied from
  `.kilo/plans/1796059439920-metaflow-skill-plan.md`.
- **Options considered:** only the `.kilo/plans` file.
- **Why:** the user asked for `@plan.md`, and plan mode could only write under `.kilo/plans/`.
- **Influenced by:** a tool permission restriction.
- **Evidence:** a session tool error, "rule prevents … edit plan.md".
- **Who:** Agent. `.kilo/` is left uncommitted as tool state.

### D10 · 2026-11-30 · Inventory approved; eval set trimmed to 15
- **Decision:** approve `task-inventory.md` as is, and drop #28 (custom decorator) from the
  eval set so it has exactly 15 task prompts.
- **Options considered:** approve; the user edits first; add scope (secrets, S3, checkpoint).
- **Why:** 16 were marked; the plan targeted about 15.
- **Influenced by:** —
- **Evidence:** the status line in `task-inventory.md`.
- **Who:** Agent → User.

### D11 · 2026-11-30 · Topic synthesis written into `references/`, not `notes/<topic>.md`
- **Decision:** skip the per-topic notes files (plan task 5). Synthesis went straight into
  `skills/metaflow-flows/references/`, and the source-organized notes (`docs-task-map`,
  `code-ground-truth`, `github-pitfalls`) hold the citations.
- **Options considered:** follow the plan literally.
- **Why:** avoid writing the same content twice.
- **Influenced by:** —
- **Evidence:** `task-inventory.md` status note.
- **Who:** Agent. **This deviates from the plan; please review.**

### D12 · 2026-11-30 · Corrections from code adopted into the skill
- **Decision:** the skill states these, verified against the code:
  - YAML Config parsing is built in (`yaml_parser`), so the docs saying "needs pyyaml" are stale.
  - `@retry` allows at most `times=4`.
  - Nested foreach is allowed.
  - Bool switch keys work.
  - A join step starts with an empty `self`.
  - `Runner` doesn't raise on step failure.
  - The Runner file must contain exactly one FlowSpec.
  - An empty foreach is an error.
- **Options considered:** follow the docs.
- **Why:** D08.
- **Influenced by:** research agents plus direct checks.
- **Evidence:** `notes/code-ground-truth.md` (file:line citations); `notes/verify-log.md`
  ad-hoc checks; `MAX_ATTEMPTS = 6` at `metaflow_config.py:622`.
- **Who:** Agent.

### D13 · 2026-11-30 · Never rely on `inputs` order
- **Decision:** hard rule 4 and the references tell agents not to depend on `inputs` order,
  even in static joins.
- **Options considered:** the docs imply that branch access by name or order is fine.
- **Why:** an observed failure.
- **Influenced by:** the verifier.
- **Evidence:** `notes/verify-log.md` run 1 (`"mean+max"` came back as `"max+mean"`).
- **Who:** Agent.

### D14 · 2026-11-30 · Verifier scope for doc snippets
- **Decision:** only markdown blocks with a real `if __name__ == "__main__":` guard are linted.
  The NBRunner notebook snippet isn't machine-verified.
- **Options considered:** install IPython and run it; skip it.
- **Why:** NBRunner refuses to run outside Jupyter.
- **Influenced by:** —
- **Evidence:** `notes/verify-log.md` run 5.
- **Who:** Agent.

### D15 · 2026-11-30 · Extra example: `custom_decorators.py`
- **Decision:** add a verified example for `user_step_decorator` and `FlowMutator`, which
  wasn't in the plan's example list.
- **Options considered:** reference prose only.
- **Why:** composition APIs are new (2.16+) and easy to get wrong. A runnable example
  backs `references/composition.md`.
- **Influenced by:** `code-ground-truth.md` (mutator `init` vs `__init__`, decorator
  placement).
- **Evidence:** `notes/verify-log.md` run 4.
- **Who:** Agent.

### D16 · 2026-11-30 · Stop after each phase
- **Decision:** stop and report at every phase boundary.
- **Options considered:** —
- **Why:** user oversight.
- **Influenced by:** —
- **Evidence:** user instruction at 18:31. Phases 2 and 3 had already been done together
  before it arrived; this was disclosed in the Phase 2+3 report.
- **Who:** User.

### D17 · 2026-11-30 · Eval prompt design
- **Decision:** prompts name the files, artifacts and step names the grader needs, but never
  the Metaflow idiom. Each states the environment ("only metaflow installed"). Fixtures
  provide inputs; setup commands create prior runs (`client-load`, `resume-failed`). The
  pytest prompt is graded with two mutant flows that the tests must catch. Mutants live in
  `fixtures/*/_grader/` and are never copied into run dirs.
- **Options considered:** open-ended prompts with LLM-only grading.
- **Why:** automated checks need stable names; withholding the idiom keeps the
  comparison fair.
- **Influenced by:** the GitHub pitfalls (P1–P19) chose which behaviors to probe.
- **Evidence:** `evals/metaflow-flows/prompts.yaml`, `rubric.md`.
- **Who:** Agent → User (the user reviewed the prompts and asked for the launch details).

### D18 · 2026-11-30 · Skill is copied into each run dir, not symlinked
- **Decision:** copy `skills/metaflow-flows/` into each with-skill run and record the
  content hash.
- **Options considered:** a symlink (plan decision 5 originally).
- **Why:** freezes the exact skill per run, and the agent can't follow a symlink back into
  the repo.
- **Influenced by:** —
- **Evidence:** `scripts/run_evals.py` `prepare()`.
- **Who:** Agent (disclosed in the Phase 4 report).

### D19 · 2026-11-30 · Kilo eval account and model
- **Decision:** runs bill the Kilo Gateway account <kilo-account-email> (team "Teagan's
  Trial"). The model is pinned to `kilo/anthropic/claude-sonnet-5.5`, a concrete version
  rather than a `~latest` alias. The launcher won't run unless `--account` matches
  `kilo profile`.
- **Options considered:** the Claude Pro subscription (before D20); other models.
- **Why:** reproducibility and an explicit billing target.
- **Influenced by:** the user asked which account would be used.
- **Evidence:** `kilo profile`, `kilo auth list` output.
- **Who:** Agent → User (the model was proposed, and the user approved the smoke test without
  changing it).

### D20 · 2026-11-30 · Harness: `kilo run` instead of `claude -p`
- **Decision:** run evals with the Kilo CLI bundled with the desktop app (7.8.27).
- **Options considered:** `claude -p` (built first, never executed).
- **Why:** user instruction.
- **Influenced by:** —
- **Evidence:** `plan.md` decision 5 (updated); `scripts/run_evals.py`.
- **Who:** User.

### D21 · 2026-11-30 · Kilo eval isolation
- **Decision:** both variants get the same isolation:
  - `XDG_CONFIG_HOME` points to an empty dir (the global `kilo.jsonc` isn't loaded)
  - `KILO_CONFIG_CONTENT` carries the eval permissions
  - `--pure` (no external plugins)
  - `--auto`, so nothing can hang on a prompt; everything risky is explicitly denied
  - the `.venv` comes first on `PATH`
  - pip is blocked
  - web, memory, code search and external dirs are denied
- **Options considered:** use the global config; set `KILO_DISABLE_PROJECT_CONFIG` (this
  would also hide the skill).
- **Why:** fair comparison, and no leakage from the user's personal config.
- **Influenced by:** `kilo debug config` and `kilo debug skill` checks.
- **Evidence:** the skill variant sees `[kilo-config, metaflow-flows]` and the baseline sees
  `[kilo-config]`; both show the eval permissions.
- **Who:** Agent.

### D22 · 2026-11-30 · Smoke test bash denial → allow output-only helpers (eval bug)
- **Decision:** allow `head`, `tail`, `wc`, `sort`, `echo`, `cd` and `pwd` in eval bash.
  `cat`, `grep` and other file readers stay denied.
- **Options considered:** allow all bash; leave as is.
- **Why:** Kilo checks each part of a compound command. `python … | tail` was denied, so
  neither smoke run executed its flow. This is a harness failure, not a skill failure.
- **Influenced by:** smoke run v1.
- **Evidence:** `ob-skills-evals/smoke-v1-bash-denied/_eval/*/events.jsonl` (bash tool
  error: "rule prevents … pattern * deny"). Smoke v2: both variants ran their flows and
  passed the `script-to-flow` checks; the skill triggered only in the skill variant.
- **Who:** Agent.

### D23 · 2026-11-30 · Eval rules added to `plan.md`
- **Decision:**
  - held-out prompts are excluded until the final check
  - the rubric and checks are frozen, and `grade.py` applies them exactly as written
  - harness-caused failures are eval bugs
  - stop after each round with a summary
  - results files must record the commit, model, prompts run and held out, the exact
    command, cost, time, and the summary table
- **Options considered:** —
- **Why:** user instruction, before round 1.
- **Influenced by:** —
- **Evidence:** `plan.md` "Eval rules".
- **Who:** User.

### D24 · 2026-11-30 · Held-out set: 3 new prompts
- **Decision:** add `heldout-includefile` (R19), `heldout-timeout` (R20) and
  `heldout-step-decorator` (R21), keeping all 15 tasks and 4 negatives in rounds.
- **Options considered:** write 3 new prompts; hold out 3 existing ones (grid-search,
  retry-flaky, card-report); the user names them.
- **Why:** keep the planned round set intact, and cover areas the round prompts don't test.
  **Caveat:** the agent that writes and refines the skill also wrote these prompts, so the
  hold-out guards against overfitting to round results, not against author knowledge.
- **Influenced by:** no held-out set existed when the eval rules were requested.
- **Evidence:** `prompts.yaml` (`held_out: true`).
- **Who:** Agent → User.

### D25 · 2026-11-30 · Pre-freeze fixes to checks
- **Decision:** before freezing:
  - add a `find(name)` helper and use it in `config-file`, `retry-flaky` and `pypi-step`.
    Expressions like `end.x == v or run[...]` raised errors before reaching the fallback.
  - `resume-failed` now checks `origin-task-id` only, because re-executed tasks also get
    `origin-run-id`, so the old check passed even if `extract` re-ran.
  - add `flow_file` to `resume-failed`.
  - add a `.charges` single-charge check to `retry-flaky`.
- **Options considered:** freeze as written.
- **Why:** these checks would have mis-graded correct or incorrect work.
- **Influenced by:** reviewing every expectation against the grader semantics.
- **Evidence:** `notes/verify-log.md` (origin metadata check).
- **Who:** Agent (made before the freeze commit).

### D26 · 2026-11-30 · Results bookkeeping
- **Decision:** `run_evals.py` writes `<round>/_eval/round.json` with:
  - the commit and skill hash
  - the model and account
  - the exact invocation, `kilo run` template and env overrides
  - prompts run and held out
  - start and finish times, and the balance before and after
- Per-session cost and tokens are summed from Kilo `step_finish` events. `--execute` refuses
  to run if `skills/` or `evals/` has uncommitted changes. `grade.py` renders
  `evals/metaflow-flows/results/<date>-<round>.md` from these.
- **Options considered:** use the balance difference only. It's polluted by the agent's own
  concurrent usage, so it's recorded but not used as the cost.
- **Why:** user requirement (D23).
- **Influenced by:** —
- **Evidence:** smoke `step_finish` events (about $0.22 for the smoke skill session).
- **Who:** User (requirements) and Agent (implementation).

### D27 · 2026-11-30 · Grader design (`scripts/grade.py`)
- **Decision:**
  - **Grading copy.** Automated checks run in a fresh copy of each run dir with `.kilo/`,
    `__pycache__/` and every dotfile except `.metaflow/` removed, so agent side effects
    like `.flaky_state` and `.charges` don't leak into the grader's re-run.
    `inspect: true` checks read the agent's own latest run.
  - **Judge.** `kilo/anthropic/claude-opus-5.5` is a different model from the agent
    (sonnet-5.5) to reduce self-preference. It runs with all tools denied and gets the
    rubric items verbatim, the prompt, the files the agent created or changed, and the
    agent's messages. It isn't told the variant, though the agent's messages may mention
    loading a skill.
  - **"With-skill beats baseline"** is measured as the combined (automated checks + rubric)
    pass rate, which must be strictly higher with the skill. The plan didn't define this.
  - **Human review.** Judge FAILs are counted but flagged "pending review" until a
    `<round>-review.yaml` entry confirms or overrides them. Eval bugs are recorded there
    and excluded from the pass-bar math.
- **Options considered:** grade in place (side effects leak); the same model as judge;
  "beats" as winning on every metric (too strict for one rep per prompt).
- **Why:** apply the frozen checks literally, with as little grader bias as possible.
- **Influenced by:** plan.md Eval rules 2 and 3.
- **Evidence:** the judge's first verdicts on `parallel-branches` (both variants 5/5 PASS,
  reasons cite specific code); about $0.08 per judgment.
- **Who:** Agent. **Please review the "beats baseline" definition.**

### D28 · 2026-11-30 · Round 1 eval bug: allow read-only `cat`/`grep`, rerun `resume-failed` for both variants
- **Decision:** add `cat *` and `grep *` to the eval bash allowlist. Re-run `resume-failed`
  for **both** variants inside round 1 with the new `run_evals.py --rerun` mode. That mode
  keeps the old dirs as `*.superseded-N`, appends a `reruns` entry to the round manifest
  rather than overwriting it, and counts superseded spend in the results. Confirm the
  judge's R09 FAIL on `cli-params`/baseline.
- **Options considered:** rerun only the skill variant; leave the harness unchanged and
  only document the bug.
- **Why:** plan.md Eval rule 3 says a harness-caused failure is an eval bug, fixed in the
  harness, with the affected runs re-run. Re-running both variants keeps the comparison
  under identical permissions.
- **Influenced by:** the round-1 triage. 19 of 38 transcripts hit at least one bash
  denial, mostly `cat`, and one of them caused a failed result.
- **Trade-off:** both variants can now `cat` or `grep` files outside the run dir, such as the
  installed Metaflow source. Two round-1 baseline sessions tried this (`card-report`,
  `loop-until-converged`). The `read`/`glob` tools stay limited by
  `external_directory: deny`, so the harness enforces this inconsistently, but it's the same
  for both variants.
- **Evidence:** `results/2026-11-30-round1.md` (eval bugs), `results/2026-11-30-round1-review.yaml`.
- **Who:** User (eval bug, rerun of both variants, cat/grep, R09). Agent (the rerun
  mechanism).

### D29 · 2026-11-30 · v2 eval set: harder prompts aimed at skill-only knowledge, in new files
- **Decision:** add `prompts-v2.yaml`, `rubric-v2.md` and `fixtures-v2/`, and leave the round-1
  set (`prompts.yaml`, `rubric.md`, `fixtures/`) frozen and unchanged. v2 has 6 prompts, each
  aimed at something the skill documents that the model may not know. Most are **silent
  failures**: the wrong code runs without an error, so the agent can't fix it from a
  traceback.

  | v2 prompt | What it probes | Silent? |
  | --- | --- | --- |
  | v2-config-anywhere | built-in `yaml_parser` with no PyYAML; Config path anchored to `__file__`; `config_expr` in `@project` | yes (cwd path, hand parser) |
  | v2-namespace-colleague | the Client namespace defaults to the current user | yes (returns the user's own older run) |
  | v2-resume-changed-upstream | `resume` clones earlier steps even if their code changed | yes (stale `extract`) |
  | v2-spin-step-test | `spin` / `Runner.spin` runs one step (2.19) | caught by mutants |
  | v2-retry-everywhere | `FlowMutator` (or default decospecs) | no |
  | v2-foreach-conditional-skip | switch in foreach; a conditional path can't go into a join | no (lint error) |

- **Check validation (new):** every v2 prompt has `_golden/` (a correct solution) and `_trap/`
  (a plausible wrong one). `grade.py --validate` must show that golden passes every automated
  item and trap fails at least one. All 6 pass this. Validation also confirmed the three silent
  behaviors on 2.19.41.
- **Runs:** 3 reps per variant (`--reps 3`), 36 sessions per model.
- **Options considered:** edit the round-1 prompts (would break the freeze); more reps of
  round 1 only (it doesn't discriminate, so reps alone won't help).
- **Why:** round 1 separated the variants by only 2 items (D28 results).
- **Influenced by:** round-1 evidence. The baseline `config-file` run hand-wrote a YAML
  parser and used a cwd-relative path, while the skill run used `yaml_parser` and
  `__file__`. Round-1 checks didn't detect this. Also `code-ground-truth.md` and
  `github-pitfalls.md` (P10, P16, P17).
- **Caveats:**
  - **Author bias.** The agent that wrote the skill also wrote v2.
  - **Leaked answers.** v2 targets are topics the skill already covers, so v2 measures
    whether the skill transmits knowledge, not whether its coverage is complete.
  - **Prompt cues.** "whoever ran it" in v2-namespace-colleague states the requirement
    explicitly.
- **Evidence:** `grade.py --validate --prompts prompts-v2.yaml` → "all checks discriminate".
- **Who:** User (harder prompts, more reps, a separate v2 file, round 1 frozen). Agent
  (prompt selection and design).

### D30 · 2026-11-30 · Cheaper model: `kilo/anthropic/claude-haiku-5.5`
- **Decision:** run v2 on both `claude-sonnet-5.5` (the round-1 model) and
  `claude-haiku-5.5`, as separate rounds with identical prompts, reps and judge
  (`claude-opus-5.5`).
- **Options considered:** `gpt-5.4-mini`, `gemini-3.5-flash`, `claude-haiku-4.5`.
- **Why:** it's the same model family as the round-1 model, so differences reflect model
  size rather than vendor style. Skills are most likely to matter for smaller models.
- **Influenced by:** user request (option c).
- **Who:** User (run a cheaper model). Agent (which model). **Please confirm the choice.**

### D31 · 2026-11-30 · Grader extensions for v2 (round-1 grading unchanged)
- **Decision:** add `runs.cwd`, `runs.files` / `checks.files`, `checks.env`, `setup` items with
  `env`, a `--validate` mode, V-items in the rubric parser, rep-aggregated tables, and a Rep
  column. The launcher skips every `_`-prefixed fixture dir (previously only `_grader`).
  `prompts_file` is recorded in each round manifest.
- **Why:** v2 needs to launch from another directory, use grader-only files, and run setup
  as multiple users. Round 1 was re-rendered and produces identical scores.
- **Who:** Agent.

### D32 · 2026-11-30 · OPEN: second `resume-failed` eval bug (`sed` denied)
- **Status:** awaiting user decision. Round 1's `resume-failed`/baseline rerun hit a denial
  on `sed -i`. Kilo's message again showed `bash "*" deny`, and the agent concluded "a project
  rule blocked all shell access". It's excluded from the round-1 pass-bar math.
- **Options:**
  1. **Allow `sed` too.** Another one-off fix. Other blocked commands will keep tripping
     agents the same way.
  2. **Switch to a deny-list.** Allow all bash, but deny package installs
     (`pip`/`uv`/`conda`), network tools (`curl`, `wget`, `git clone`), and destructive
     commands outside the run dir. This stops the misleading "all bash denied" message
     for ordinary commands.
  3. **Leave as is.** Accept that the harness sometimes misleads agents.
- **Recommendation:** option 2, then rerun `resume-failed` (both variants) before v2.
- **Resolution (2026-11-30):** the user chose the deny-list (option 2). Implemented in D33.
- **Who:** User.

### D33 · 2026-11-30 · Isolated eval sandbox + bash deny-list
- **Decision:**
  - **Sandbox.** All eval runs now live in `$TMPDIR/mf-skill-sandbox/` (`runs/` plus `venv/`).
    The agents' Python env is a fresh venv with `metaflow==2.19.41` and `pytest` **from PyPI**,
    not the repo's editable `sources/metaflow` clone. That means `metaflow.__file__` and
    tracebacks no longer point into the repo. The sandbox name doesn't contain "ob-skills".
  - **Environment.** Inherited variables that mention the repo (including `OLDPWD` and repo
    `PATH` entries) are dropped.
  - **Bash deny-list.** Bash is allowed by default, with denies for:
    - package installs: pip, uv, conda, brew, npm
    - network tools: curl, wget, git, ssh
    - sudo and filesystem-wide `find`
    - any command referencing `~/code`, `ob-skills`, Kilo or Claude config and credentials,
      `.ssh`, or `.metaflowconfig`

    The file tools stay limited by `external_directory: deny`.
  - **Round-1 data.** The round-1 directory moved into the sandbox (`runs/2026-11-30-round1`)
    so its rerun paths don't trip the `ob-skills` deny. The grader now resolves run dirs
    relative to the round dir.
- **Options considered:** keep the allow-list and add `sed` (option 1); give agents a fake
  `HOME` (breaks Kilo auth); OS-level sandboxing (`sandbox-exec` is deprecated on macOS and
  not set up here).
- **Why:** the user asked for evals in a new, isolated directory with no access to base data,
  and chose the deny-list.
- **Evidence:**
  - All 38 round-1 sessions re-graded under the PyPI sandbox venv: automated results are
    identical (0 differences).
  - `grade.py --validate --prompts prompts-v2.yaml` passes in the sandbox.
  - A permission probe (one Haiku session, $0.004):
    - allowed: `ls`, `echo`/`cat`, `sed -i`, python (metaflow resolves to the sandbox venv)
    - denied: `cat <repo>/README.md`, `ls ~/code`, `cat ~/.local/share/kilo/auth.json`,
      `pip install`, `curl`
- **Residual risk:** the deny-list matches command strings, so it isn't a hard sandbox. A
  determined agent could reach `~/code` indirectly, for example through Python file I/O.
  Network access from Python (`urllib`) isn't blocked. Both variants have the same exposure.
- **Who:** User (deny-list, isolated directory). Agent (implementation).

### D34 · 2026-11-30 · v2 check correction: `v2-config-anywhere` artifact lookup
- **Decision:** in `prompts-v2.yaml`, this prompt's expectations change from `find(name)` to a
  new grader helper `field(name)`. `field` returns artifact `name`, unwrapping it if the value
  is a dict that itself contains `name`. Otherwise it returns key `name` from any dict
  artifact, checking the end step first. Every other check is unchanged. Rounds that used
  this prompt were re-graded; no sessions were re-run.
- **Why:** the prompt says "Store `features`, `model_name`, `depth` (from model.params) and the
  project name as an artifact `project`". In the first v2 round, 4 of 6 Sonnet sessions (2
  with the skill, 2 without) read that as one `project` artifact bundling all four values.
  That's a valid reading. The frozen check accepted only separate artifacts, so every one of
  those sessions failed even though the flows ran correctly. Under Eval rule 2 that's a check
  defect, so the fix is a dated decision plus a re-grade. The prompt text is unchanged, so the
  sessions stay valid.
- **Options considered:**
  - Reword the prompt and re-run. That costs sessions and breaks comparability with runs
    already made.
  - Count the sessions as failures. That would grade the prompt's ambiguity, not the skill.
- **Evidence:**
  - Before the fix, every session failed `project` and 4 failed `features`/`model_name`/`depth`
    with "no step has artifact".
  - After the fix, all 6 pass 9/9 automated items.
  - `--validate` still shows golden 9/9 and trap 2/9.
- **Who:** Agent, under Eval rule 2. **Flagged for user review.**
- **Superseded 2026-12-01 by D38:** the user declined in-place corrections. The edit to
  `prompts-v2.yaml` was reverted (the file is byte-identical to frozen commit `68c42d3` again),
  and the `field()` check now lives in `prompts-v2.1.yaml`.

### D35 · 2026-11-30 · Trigger detection broadened (eval bug in the detector)
- **Decision:** the skill counts as triggered if the session calls the `skill` tool for
  `metaflow-flows`, **or** uses any file tool or bash command on a path inside
  `skills/metaflow-flows/`. Previously only the `skill` tool and reads of `SKILL.md` counted.
  `grade.py` now recomputes triggers from transcripts and keeps the launcher's value as
  `triggered_launcher`.
- **Why:** Haiku skill sessions read `references/parameters-and-configs.md` directly, then
  used `yaml_parser` as it recommends, but were recorded as "not triggered". That's a
  detector defect, which makes it an eval bug.
- **Evidence:** in `v2-haiku/v2-config-anywhere/skill-1`, the transcript reads the skill's
  reference file and the agent says "The skill confirms the design: … `parser=yaml_parser`".
  Recomputing round 1 and v2-sonnet with the new detector changed **no** values: 0 flips,
  and no negative prompt became triggered.
- **Who:** Agent (proposal). **Accepted by the user 2026-12-01.**
- **Follow-up (2026-11-30):** `grade.py` saved `grades.json` *before* recomputing triggers,
  so the JSON kept launcher values while the `.md` report used recomputed ones. This is
  fixed; both files now agree. Final recount for v2-haiku: 7 of 18 skill sessions
  triggered (launcher said 3). Round 1 and v2-sonnet are unchanged.

### D36 · 2026-11-30 · v2 rounds run (sonnet-5.5, haiku-5.5); R07 defect proposed, not applied
- **Decision:** both v2 rounds ran at commit `e2c567b` (skill hash `e3a9f14a4bce`) in the
  sandbox (D33), with 3 reps per variant. Judge FAILs were reviewed by the agent. The
  R07-on-foreach issue is written up in `results/2026-11-30-v2-review-proposals.md`. It
  **wasn't applied**, because the rubric is frozen and the user decides.
- **Who:** User (launch). Agent (review proposals).

### D37 · 2026-12-01 · Repo integrity check and leakage audit (no new runs)
- **Repo check:**
  - **`sources/` is missing** from the working tree. It's gitignored and was never committed,
    so it can only be restored by re-cloning (metaflow was at `2551e21`). Because of that,
    `.venv` (an editable install of `sources/metaflow`) no longer imports metaflow.
  - **`flows/` and `test/metaflow-flows/{references,examples}`** are empty, untracked
    directories. They come from a separate, manually started Kilo app session
    (`ses_dd13e44c5ffe…`, "Create new Metaflow workflow", started 15:19). It was prompted with
    a copy of the skill at `test/metaflow-flows/SKILL.md`, wrote `flows/lr_sweep_flow.py`
    plus its test, and built a venv in `$TMPDIR/kilo/mfenv`. Its only `rm` was
    `rm -rf .metaflow __pycache__ .pytest_cache` inside `flows/`.
  - **Timing.** The test/flows files were removed and `sources/` deleted between about
    15:25 and 15:32 local time, after every eval session had ended (last at 14:49). No eval
    transcript mentions the repo, and no tool call in that manual session deletes
    `sources/`. The cause isn't determined; a `~/code/.DS_Store` change at 15:34 suggests
    Finder.
  - **Left untouched for the user to decide.** The eval tooling doesn't need `sources/` (the
    sandbox venv uses PyPI metaflow), so scripts now run with the sandbox Python.
  - **Everything else is committed:** skill, research, evals (v1, v2, fixtures, results) and
    scripts. `.kilo/plans/` is untracked on purpose. `PROCESS.md` is referenced in the README
    but not written yet (Phase 5).
- **Leakage audit** (`scripts/audit_leakage.py` → `results/2026-11-30-leakage-audit.{md,json}`):
  - Read-only. Covers all 118 sessions: round 1 (including superseded eval-bug sessions),
    v2-sonnet, v2-haiku and the smoke test.
  - Paths are extracted from every tool call:
    - built-in tools: `filePath` / `path` / `pattern`
    - bash: absolute paths, `~` / `$HOME`, and `../` paths resolved with `cd` tracking
  - **Sensitive paths:** **0 completed** tool calls touched the repo (including `sources/`,
    `.venv`, `.kilo`), `~/code`, `~/.config/kilo`, Kilo data, `~/.kilo(code)`, `~/.claude`,
    `~/.agents` or `~/.ssh`. **2 denied:** in round 1, the baseline `card-report` session tried
    `cat .../ob-skills/sources/metaflow/...` and was blocked.
  - **Built-in file tools:** **0 completed** calls outside the run dir; 2 denied (round-1
    baseline `glob` in `/Library/Frameworks`). They're restricted by
    `external_directory: deny` in the per-session config (`KILO_CONFIG_CONTENT`). Kilo
    reports the denial as `{"permission":"external_directory","action":"deny"}`.
    Default `glob`/`grep`/`list` paths are the project (run) dir.
  - **Bash outside the run dir that completed:** reads of the installed metaflow source in the
    sandbox venv's site-packages (v2-sonnet: 16 baseline, 2 skill), `/tmp` scratch files,
    and one `ls ~/.metaflow` (nonexistent). The rest are false positives from text in heredocs.
    **Finding:** bash commands on `$TMPDIR` paths (`/private/var/folders/...`) completed,
    while `/tmp` paths were denied by `external_directory`. So `external_directory` doesn't
    confine bash within the sandbox, and a session *could* have read a sibling run dir.
  - **Skill exposure to baselines:** across all 59 baseline transcripts, 0 tool inputs or
    outputs reference `.kilo/skills`, `metaflow-flows`, `SKILL.md` or a `skill-N` run dir,
    and 0 `skill`-tool calls were made.
  - **Repo path in tool output:** round 1 only, in 4 sessions (3 baseline, 1 skill). Round 1's
    Python env was the repo's editable install, so tracebacks showed
    `/Users/.../ob-skills/sources/...`. No content beyond the path was exposed. v2: 0
    sessions, because of the sandbox venv (D33).
- **Global skill folders during baselines:** none exist (`~/.config/kilo/skills`, `~/.kilo`,
  `~/.kilocode`, `~/.claude/skills`, `~/.agents` are all absent). The isolated
  `XDG_CONFIG_HOME` dirs contain only Kilo bookkeeping (`kilo/.gitignore`, a migration marker).
  No `.kilo`/`.kilocode`/`.claude`/`.agents`/`.opencode` dir exists in any ancestor of
  either run root. `kilo debug skill` with the eval env finds only the built-in `kilo-config`
  in baseline dirs, and `metaflow-flows` only inside each skill run's own `.kilo/skills`. The
  manual session's `test/metaflow-flows` copy existed 15:13–15:25, inside the repo (no run dir
  is under it) and after all eval sessions had ended.
- **Limits of the audit:** paths built dynamically in Python (string concatenation,
  `os.listdir` walks) aren't visible in tool-call text. The skill-exposure scan of tool
  *outputs* covers the case where such access returned skill content.
- **Who:** User (audit request). Agent (execution).

### D38 · 2026-12-01 · Grading: accept D35; D34 and R07 corrected via rubric-v2.1, not by overriding verdicts
- **Decision:**
  - D35 (broadened trigger detection) is accepted.
  - For D34 and R07, no verdict is overridden. The frozen v2 files stay as the **raw** grading.
    `prompts-v2.yaml` was restored byte-for-byte to `68c42d3`, undoing D34's in-place edit.
  - **New corrected set:** `rubric-v2.1.md` documents both corrections, and rewrites R07 to
    allow the pass-through step and enclosing foreach join that Metaflow requires.
    `prompts-v2.1.yaml` is v2 with D34's `field()` check and `rubric_file: rubric-v2.1.md`.
  - **Re-grade.** Every v2 session, both variants and both models, was re-graded twice:
    - **raw:** canonical `results/<round>.{md,grades.json}`
    - **corrected:** `results/<round>.v2.1.{md,grades.json}`

    Side by side: `results/2026-11-30-v2-raw-vs-v2.1.md`.
- **Method:**
  - Automated checks were re-executed for every session.
  - Judge verdicts were reused (`grade.py --reuse-judge`) only for rubric items whose text is
    byte-identical between the two rubrics. The judge was asked again only for R07, the one
    changed item, so the difference between the two gradings is exactly the correction and
    not judge noise.
  - Verification: the raw re-grade reproduces every recorded judge verdict (0 changes).
    v2.1 differs only in R07 (1 Sonnet and 4 Haiku sessions FAIL→PASS) and in D34's automated
    items (6 Sonnet `config-anywhere` sessions). New judge spend: $0.49.
- **Results (combined automated + rubric):**

  | Round | Variant | raw (v2) | corrected (v2.1) |
  | --- | --- | --- | --- |
  | v2-sonnet | skill | 98/111 (88%) | 109/111 (98%) |
  | v2-sonnet | baseline | 88/111 (79%) | 110/111 (99%) |
  | v2-haiku | skill | 108/111 (97%) | 109/111 (98%) |
  | v2-haiku | baseline | 102/111 (92%) | 105/111 (95%) |

  The raw Sonnet win for the skill (88% vs 79%) comes entirely from the D34 check defect,
  which hit the baseline harder (all 3 baseline sessions bundled the values into `project`).
  Corrected, Sonnet is a tie, with the baseline one item ahead. The Haiku advantage holds
  under both gradings.
- **Options considered:** override verdicts in the review file (declined by the user);
  re-judge everything under v2.1 (rejected because judge noise on unchanged items would
  blur the correction).
- **Who:** User (approach). Agent (implementation).

### D39 · 2026-12-01 · Next runs launch in parallel, with per-session sibling isolation
- **Decision:**
  - `run_evals.py --parallel N` (default 6) runs sessions concurrently with a thread pool.
    Each session has its own run dir, Metaflow datastore and transcript.
  - Every session also gets its own permission config (`session_permissions`): the shared
    deny-list, plus a deny for every path under both eval roots (`/var` and `/private/var`),
    then a re-allow for its own run dir (last match wins).
- **Why:**
  - The user asked for parallel runs.
  - D37 showed `external_directory` doesn't confine bash within `$TMPDIR`. With concurrent
    sessions, a baseline could otherwise reach a live sibling skill run's `.kilo/skills`.
  - Relative escapes (`../../x`) aren't caught by string patterns, so
    `scripts/audit_leakage.py` runs after every round as the detection layer (plan.md Eval
    rule 7).
- **Evidence:**
  - Parallel `--prepare-only` of all 36 v2 run dirs took 10s, with all fixtures and setup
    correct.
  - `kilo debug config` in a prepared baseline dir shows the expected rule order: `*` allow,
    then the shared denies, then both eval roots denied, then the own run dir allowed.
  - No sessions were launched.
- **Risks:** concurrent Kilo processes share `~/.local/share/kilo` (session DB). This is
  untested at N=6. If sessions fail for harness reasons, those are eval bugs, re-run
  sequentially.
- **Who:** User (parallel). Agent (isolation design).

### D40 · 2026-12-01 · Check run setup: no skill/prompt/rubric edits; tooling for diagnostic, hard stops, load report
- **Decision:** tonight's run checks results only. Only scripts changed (commit `a47e657`
  before launch):
  - `run_evals.py`:
    - `--variant all|diagnostic`
    - `--budget` (agent USD) and `--max-harness-errors` hard stops. A harness error is a
      non-zero exit, a timeout, or 0 tokens.
    - rep-major ordering, so every prompt/variant gets rep N before any rep N+1
  - `grade.py`: renders every variant in the manifest; `--judge-budget`.
  - `audit_leakage.py --rounds`; `compare_grades.py` handles diagnostic.
  - New `skill_load_report.py`: first N tool calls per with-skill session, and whether
    SKILL.md was loaded before the first write.
- **Example verification:** run with `--docs` and saved to
  `notes/verify-2026-12-01.txt`. All 13/13 pass, including a real `@pypi` resolution (41s).
  It used the sandbox PyPI metaflow 2.19.41, because the repo `.venv` is an editable install
  that broke while `sources/` was missing.
- **Repo state found at session start:**
  - `sources/` has been restored (metaflow at `2551e21`, the same commit as researched).
  - There's a new user commit `881cdf5` (`.gitignore` gains Kilo local data).
  - Skill and evals are unchanged since `ae3d635` (0-line diff).
- **Budget:** the user set a hard limit of $25. The launcher got `--budget 18` and the
  grader `--judge-budget 5` (plus 1 for the raw re-judge), leaving headroom.
- **Who:** User (scope, limits). Agent (tooling).

### D41 · 2026-12-01 · Diagnostic variant
- **Decision:** a third variant labeled **diagnostic**. The skill is installed exactly as in
  `skill`, and the prompt is prefixed at launch with "Use the metaflow-flows skill for this
  task: load it and follow it before writing any code." Prompt files aren't edited.
  `meta.json` records the preamble. The judge sees the original prompt text, so verdicts
  aren't influenced by it. Diagnostic sessions are excluded from the pass bar, and they're
  reported in their own rows.
- **Why:** to separate the skill's content (what it does when loaded) from triggering
  (whether Haiku loads it).
- **Options considered:** inject SKILL.md into the prompt. Rejected, because it would bypass
  the harness's real loading path and the references.
- **Who:** User (request). Agent (wording, mechanics).

### D42 · 2026-12-01 · Check run results: v2.1 on Haiku, 5 reps, plus diagnostic
- **Run:** 90 sessions run one at a time (`--parallel 1`) at commit `a47e657`, skill hash
  `e3a9f14a4bce`. 0 harness errors, no stop triggered. Cost: agent $0.71 + judge $2.57 =
  $3.29. Wall time 53 min.
- **Results (combined, raw → v2.1):**
  - skill: 96% → 96%
  - baseline: 91% → 93%
  - diagnostic: 97% → 97%

  With-skill beats baseline under both gradings.
- **Skill loading** (SKILL.md before code): skill 17/30, diagnostic 30/30. Without the hint,
  loading depends on the prompt: 5/5 on config, namespace and foreach, but 0/5 on spin,
  1/5 on retry, 2/5 on resume.
- **Content gap confirmed:** on `v2-config-anywhere`, diagnostic sessions loaded SKILL.md
  first in 5/5, yet only 1/5 used `yaml_parser`. So the YAML failure is a content-salience
  problem in the skill, not a triggering problem. It's a candidate refinement: a hard rule
  in SKILL.md.
- **Leakage:** 0 sensitive-path calls, 0 baseline exposure (30 transcripts), 0 repo paths in
  output. The 5 flagged non-sensitive hits are parser false positives (checked by hand).
- **Note on raw vs corrected cost accounting:** the raw file's judge cost ($2.57) includes
  the v2.1 judging it reused. It isn't additive with the v2.1 file ($2.27).
- **Artifacts:** in `results/`:
  - `2026-12-01-v2.1-haiku-check-summary.md` (start here)
  - `.md` / `.v2.1.md` reports and grades
  - `-raw-vs-v2.1.md`
  - `-leakage.{md,json}`
  - `-first-calls.md`
- **Who:** Agent (execution). User reviews.

### D43 · 2026-12-01 · Refinement 1: make config-file guidance salient in SKILL.md
- **Decision:** the first skill edit since `e517977`. Scoped to configs only, at the user's
  request.
  - **SKILL.md hard rule 9 rewritten.** Settings files go in a `Config` (never a `Parameter`
    path, `open()` or `sys.argv`), and the YAML is parsed with the built-in `yaml_parser`
    ("never write your own YAML parser").
  - **New SKILL.md section "Settings from a config file".** A complete flow with a `Config`
    path anchored to `__file__`, `parser=yaml_parser`, `config_expr` in `@project`, and Config
    values in `@retry`/`@timeout`. Below it:
    - the exact switch command `--config <name> <file>` before `run`, with a note that no
      `--<name>` option exists
    - `--config-value` replaces the whole config
    - the don'ts
  - **`references/parameters-and-configs.md`:** three more "Common mistakes" entries
    (hand-written parser, `--<name>`, Parameter path / import-time loading).
  - **New verified example** `examples/config_file_flow.py` (+ `config.yaml`,
    `config_file_alt.yaml`). The SKILL.md block must match it verbatim; `verify_examples.py`
    gained a `<!-- verify-same-as: ... -->` marker. 15/15 checks pass
    (`notes/verify-2026-12-01-refine1.txt`).
- **Why:** the overnight check (D42) found:
  - 13 of 17 failures were on `v2-config-anywhere`.
  - Diagnostic sessions loaded SKILL.md first in 5/5 yet used a hand-written parser in 4/5,
    because SKILL.md never mentioned `yaml_parser` (only a reference file did).
  - Two R02 failures wrote `--settings other.yaml`.
  - 7 skill/baseline sessions used a Parameter path.
- **Facts checked before writing** (sandbox metaflow 2.19.41):
  - the snippet runs from another cwd
  - `--config <name> <file>` switches files
  - `--settings` / `--<name>` gives "no such option"
  - `--config-value` with a partial dict breaks (whole-config replacement)
- **Overfitting risk, mitigated but not removed:** the guidance targets exactly what
  `v2-config-anywhere` checks (`@project`, `@retry`, `@timeout`, works-from-any-cwd, switching
  files). The snippet uses neutral names (`cfg`, `ConfigFileFlow`) rather than the prompt's
  `settings`/`TrainFlow`. The held-out prompts (v1 `heldout-*`) don't test configs, so a gain
  here won't be independently confirmed until a fresh config prompt is written.
- **Not changed:** prompts, rubric, fixtures, and every other part of the skill.
- **Who:** User (refine configs). Agent (content).

### D44 · 2026-12-01 · Refinement 1 results (Haiku rerun), plus a load-report fix
- **Run:** `2026-12-01-refine1-haiku`, 90 sessions run one at a time at skill `c2001e1`
  (hash `a7f2ff36`), with conditions identical to the overnight check. 0 harness errors.
  Cost $3.43 (agent $0.70, judge $2.73).
- **Results (v2.1 combined, before → after):**
  - skill: 96% → 96%; sessions fully passing 24/30 → 27/30
  - baseline (control): 93% → 96%
  - diagnostic: 97% → 100%; sessions fully passing 26/30 → 30/30
  - `v2-config-anywhere` sessions fully passing: skill 0 → 4, diagnostic 1 → 5, baseline 0 → 1
  - V01: skill 1 → 5, diagnostic 1 → 5
  - `yaml_parser` used in 10/10 skill and diagnostic config sessions (was 2/10)
- **Interpretation:**
  - **The config fix works when the guidance is seen.** The overall skill score didn't move,
    because of one edit-induced failure plus noise. skill-3 copied the snippet's neutral name
    `cfg` instead of the requested `settings`.
  - **Noise level:** the baseline control moved +2 sessions with no change, so the noise at
    5 reps is about ±1–2 sessions per cell.
  - **Triggering is too noisy at 5 reps.** SKILL.md was loaded before code in 17/30 → 7/30
    sessions with an unchanged description.
- **Load-report fix:** `skill_load_report.py` now also counts bash reads of SKILL.md
  (`cat .kilo/skills/metaflow-flows/SKILL.md`). Previously only the `skill`/`read` tools
  counted, so it undercounted. Both rounds' first-call reports were regenerated: overnight
  check unchanged (17/30, 30/30), refine 1 = 7/30 (was 6/30).
- **Harness note:** the sibling-run deny (D39) blocked one diagnostic session's command that
  contained its own absolute path. The session recovered and passed. To investigate.
- **Candidate next edits (not made):**
  - In the snippet, tell agents to rename `cfg` to the name the user asked for.
  - A fresh, non-held-out config prompt, to check this gain without overfitting.
- **Who:** User (refine configs, rerun). Agent (execution, analysis).

### D45 · 2026-12-01 · Isolation-rule fix and rename note (refinement 2)
- **Isolation fix:** `run_evals.py` now launches each session with
  `--dir`/cwd = `realpath(run_dir)` (the `/private/var/...` spelling that `pwd` returns).
  `session_permissions` sets `external_directory` to deny everything except both spellings
  of the session's own run dir.
- **Root cause:** the refine-1 denial came from `external_directory`, not the bash
  deny-list. Kilo was given `--dir /var/...`, but the agent used the `/private/var/...` path
  from `pwd`. Kilo compares lexically, so it treated that as an external dir.
- **Verified** with a 1-session Haiku probe ($0.004):
  - allowed: own dir by both spellings, and `cd <own> && …`
  - denied: a sibling run dir (both spellings), and the repo README
- **Rename note:** SKILL.md's config section now says `cfg` / `ConfigFileFlow` /
  `config.yaml` are placeholders. If the user names the config or its option, use that name
  in `Config(...)`, the class attribute and `config_expr`. This addresses refine-1 skill-3,
  which copied `cfg` instead of the requested `settings`. The snippet itself is unchanged.
- `verify_examples --docs`: 15/15 (`notes/verify-2026-12-01-refine2.txt`).
- **Who:** User (request). Agent (diagnosis, implementation).

### D46 · 2026-12-01 · Config confirmation on Haiku (refinement 2)
- **Run:** `2026-12-01-refine2-config-haiku`: v2-config-anywhere only, skill / baseline /
  diagnostic × 5, sequential, skill hash `e46d1197`. Cost $0.71. 0 harness errors.
- **Results (fully pass, refine 1 → refine 2):**
  - skill: 4/5 → 2/5
  - diagnostic: 5/5 → 3/5
  - baseline: 1/5 → 0/5
  - automated: skill 41 → 45/45, diagnostic 45/45
  - V01: diagnostic 5/5, skill 3/5
- **Interpretation:**
  - **The rename fix worked.** All Config users named it `settings`, and no
    automated failure remains.
  - **The parser/Config fix holds when the skill is loaded.**
  - **The remaining losses** are R02: 3 sessions documented a nonexistent `--settings` flag
    in the docstring while using `--config settings` themselves. There were also 2 skill
    sessions that never loaded SKILL.md.
  - **Not a confirmed net gain** over refine 1; it's within noise at 5 reps.
- **Candidate next edit (not made):** put "write `--config <name> <file>` in docstrings;
  there is no `--<name>` flag" directly beside the rename note.
- **Who:** User (request). Agent (execution, analysis).

### D47 · 2026-12-01 · Held-out final check (Haiku, Sonnet; 1 rep, skill vs baseline)
- **Run:** the 3 held-out prompts were run for the first time, with v1 `prompts.yaml` +
  `rubric.md` (R19–R21). They ran in parallel (`--parallel 6`), the first use of D39, with 0
  harness errors. Cost: Haiku $0.40, Sonnet $1.32.
- **Results (combined):**
  - Sonnet: skill 20/20 (100%) vs baseline 19/20 (95%)
  - Haiku: skill 17/20 (85%) vs baseline 18/19 (95%)
  - All automated checks pass in all 12 sessions.
- **Haiku skill losses:**
  - timeout: the skill wasn't loaded, so the timeout was hand-rolled.
  - step-decorator: the skill was loaded, but the agent wrote a plain wrapper. SKILL.md
    never mentions `user_step_decorator` (only `references/composition.md` does), the same
    salience gap seen with YAML.
- **Status:** held-out prompts are now spent. Per Eval rule 1 they shouldn't drive skill
  edits. Any follow-up on custom-decorator salience needs a new, non-held-out prompt.
- **Leakage (all 3 new rounds):** 0 sensitive access, 0 baseline exposure, 0 own-dir
  denials (D45 holds).
- **Results file:** `results/2026-12-01-final-check-summary.md`.
- **Who:** User (request). Agent (execution, analysis).

### D48 · 2026-12-01 · Close-out: README, PROCESS.md, PR description (no skill change)
- **Decision:**
  - `README.md` is updated: status v1 (evaluated), coverage, results summary, **Known
    limitations** (each limitation backed by a results file), the full repository layout and
    how to reproduce.
  - `PROCESS.md` is the reusable phase-by-phase checklist, with the lessons from D22–D47.
  - The PR description draft is in `research/metaflow-flows/pr-description.md`.
  - Committed on branch `metaflow-workflows`. Not pushed.
- **Who:** User (request). Agent (content).

### D49 · 2026-12-01 · Repo reorganization before deployments (no content changes)
- **Decision:** the published skill stays in `skills/metaflow-flows/`. Everything used to
  build and evaluate it moved under `metaflow-flows/` with `git mv` (100 tracked files, all
  recorded as renames):

  | Before | After |
  | --- | --- |
  | `plan.md` | `metaflow-flows/plan.md` |
  | `research/metaflow-flows/` | `metaflow-flows/research/` (this file included) |
  | `evals/metaflow-flows/` | `metaflow-flows/evals/` |

  These stay at the root: `scripts/` (shared), `PROCESS.md`, `README.md`, `LICENSE`.
  `sources/` also stays at the root: it's untracked, and the next Outerbounds skill will use
  the same clones.
- **Scripts:** all six now **require `--skill <name>`**. Paths come from one helper,
  `run_evals.skill_paths(skill)`: `skills/<skill>`, `<skill>/evals`, `<skill>/evals/results`,
  `<skill>/research`.
  - `verify_examples.py` takes `--skill` instead of a positional skill dir.
  - `audit_leakage.py` defaults its output to `<skill>/evals/results/leakage-audit`.
  - `compare_grades.py` and `skill_load_report.py` no longer hard-code `metaflow-flows`.
  - The diagnostic preamble is a template filled with the skill name. For `metaflow-flows`
    the text is unchanged.
  - An unknown skill exits with a clear error.
- **Launcher fix found during validation:**
  - **What happened.** A Finder `.DS_Store` appeared in `skills/metaflow-flows/` at 09:12:46,
    during the refine-2 config round. It changed `skill_hash` (to `2aa1185806a1`) and was
    copied into 9 of that round's 10 skill/diagnostic run dirs. Transcripts show it only in
    3 directory listings; no agent read it, so no grade is affected.
  - **The fix.** `skill_hash` and the skill copy now exclude OS/cache junk (`.DS_Store`,
    `__pycache__`, `*.pyc`, `.metaflow*`, `.pytest_cache`). The working tree hashes to
    `e46d1197b868` again, matching the committed tree and the recorded refine-2 hash.
- **`.gitignore`:** restructured with comments. Root-only paths are anchored (`/sources/*/`,
  `/.venv/`), so the patterns no longer match nested dirs such as a future
  `<skill>/sources/`. Patterns for files generated anywhere are kept, and `.metaflow_spin/`
  and `.pytest_cache/` were added. `.kilo/` stays ignored.
- **Docs updated:**
  - README: layout, scripts, reproduce commands, results links.
  - `PROCESS.md`: `<skill>/research|evals`, and every script takes `--skill`.
  - `metaflow-flows/plan.md`: layout and paths.
  - PR description; `notes/environment.md` verifier usage.
- **Deliberately not edited:**
  - the frozen eval files (`prompts*.yaml`, `rubric*.md`), whose comments still say
    `evals/metaflow-flows/...`
  - generated results files and historical logs (`results/*`, `notes/verify-*.txt`,
    `notes/verify-log.md`)
  - earlier entries in this log

  These are records of what was run, at the paths of the time. This entry's table maps old
  paths to new ones.
- **Validation** (sandbox PyPI metaflow 2.19.41; no new agent sessions, no judge calls, $0):
  - `verify_examples.py --skill metaflow-flows --docs`: 15/15 pass.
  - `grade.py --skill metaflow-flows --validate`: v2 and v2.1 both show "all checks
    discriminate".
  - **Automated checks re-run** through the new paths (`--no-judge`, temporary tag deleted
    afterwards): 0 differences against committed grades across 27 sessions and 165 items.
    - heldout-sonnet (v1 prompts): 6 sessions
    - refine2-config (v2.1): 15 sessions
    - round 1 (resume-failed, client-load, pytest-flow, including mutants): 6 sessions
  - **Regenerated reports are byte-identical** to the committed files:
    - `compare_grades` (v2 and check)
    - `skill_load_report` (3 rounds)
    - `audit_leakage` (final)
  - `run_evals.py`: dry run, plus `--prepare-only` for v2.1 (all 3 variants) and the v1
    held-out prompt. Fixtures, setup and the skill copy are correct, and grader-only dirs
    were excluded.
  - Every script refuses to run without `--skill`.
- **Not changed:** the skill content (the committed tree hash `e46d1197b868` is unchanged).
- **Left for the user:** the untracked, empty `test/` dir (from the manual session, D37).
- **Who:** User (layout, scope). Agent (implementation, `.DS_Store` fix, validation).

### D50 · 2026-12-01 · Per-skill sources and venv, per-skill README, general PROCESS.md
- **Decision:** each top-level folder is independent, so the repo can hold several skills
  (next: deployments).
  - **Sources:** `sources/` → `metaflow-flows/sources/`, with a plain `mv` because it's
    untracked. The clones are unchanged: metaflow @ `2551e21`, metaflow-docs @ `1d02321`.
    The next skill gets its own `<skill>/sources/`.
  - **Venv:** the root `.venv` was an editable install of `sources/metaflow`, which broke when
    sources moved. It was rebuilt as `metaflow-flows/.venv` (uv, editable
    `metaflow-flows/sources/metaflow` + pytest, metaflow 2.19.41) and the root `.venv`
    removed. It belongs to this skill.
  - **`.gitignore`:** `/sources/*/` became `/*/sources/` (every skill's sources), and `/.venv/`
    became `.venv/`.
  - **`metaflow-flows/README.md` (new):** what's in the folder, where to start, status,
    coverage, results, known limitations, and how to rerun (clone, venv, verify, sandbox,
    validate, launch, grade, audit). The skill-specific sections moved here verbatim from the
    root README, with links made relative to the folder.
  - **Root `README.md`:** now a repo overview: the skills table with purposes (deployments
    listed as planned), install, folder layout and its independence contract, shared
    tooling, and how to build a new skill.
  - **`PROCESS.md`:** now skill-neutral. It gained a "Folder contract" section, and every
    script reference uses `--skill <skill>`. The metaflow-specific content moved into
    `metaflow-flows/plan.md` → new **"Process adaptations"** table: sources, ground-truth
    files, Kilo harness flags and isolation details, models, costs, and all D-number
    lessons. PROCESS.md says skill-specific differences go in each skill's plan.
- **Updated paths:**
  - `metaflow-flows/plan.md`
  - `research/notes/{code-ground-truth,docs-task-map,environment}.md`
  - `pr-description.md`, which now points to `metaflow-flows/README.md` for limitations
  - comments in `run_evals.py` and `audit_leakage.py`, plus the audit report's
    "Sensitive" header line
  - `grade.py` usage text, whose "Grading:" line now records the real interpreter
    (`sys.executable`) instead of a hard-coded `.venv/bin/python`

  Historical records (results, verify logs, earlier decisions, frozen eval files) are
  unchanged, per D49. `metaflow-flows/README.md` notes the old paths.
- **Validation** (no agent sessions, no judge calls, $0):
  - `verify_examples.py --skill metaflow-flows --docs`: 15/15 with the rebuilt
    `metaflow-flows/.venv` (editable install of the moved clone) and 15/15 with the
    sandbox PyPI venv.
  - `--validate`: v2 and v2.1 both show "all checks discriminate".
  - **Automated checks re-run:** 0 differences against committed grades across 21 sessions
    and 153 items (refine2-config under v2.1, heldout-sonnet under v1).
  - **Regenerated reports:**
    - `compare_grades`, and `skill_load_report` for 3 rounds: byte-identical
    - `audit_leakage`: JSON identical. The `.md` differs only in the intentionally updated
      header line.
  - **Audit categories:** the audit still classifies `metaflow-flows/sources/...` and
    `metaflow-flows/.venv/...` as sensitive repo paths.
  - **Launcher:** prepare-only for all 3 variants works.
  - The skill hash is still `e46d1197b868`.
  - The tutorial runs from the new sources path. Its empty `.metaflow/` was removed.
  - A grep of the living docs and scripts finds no remaining reference to the old root
    `sources/` or the root `.venv`.
- **Not changed:** the skill, prompts, rubrics, fixtures, results.
- **Who:** User (layout, README split, general PROCESS.md). Agent (venv relocation, the
  Process adaptations table, validation).

### D51 · 2026-12-01 · Privacy redaction of results and logs (no content change)
- **Decision:** in tracked files, these strings were replaced:

  | Original | Replaced with |
  | --- | --- |
  | `/private/var/folders/<id>/T` and `/var/folders/<id>/T` (including truncated forms) | `$TMPDIR` |
  | `/Users/<me>/code/ob-skills` | `<repo>` |
  | `/Users/<me>` | `~` |
  | the Kilo billing account email | `<kilo-account-email>` |

  This covered 31 files (29 in `evals/results/`, plus `research/decisions.md` and
  `research/notes/verify-2026-12-01.txt`): 720 temp-path, 22 repo-path, 20 home-path and
  33 email replacements. Grades, verdicts, costs and every other value are unchanged, and
  all JSON files still parse.
- **Options considered:** redact in place; delete the results; leave them.
- **Why:** the repo is being prepared for a public fork and PR (deployments D20). Redaction
  isn't a frozen-grading change (eval rules 2/9): no check, rubric or verdict changed.
- **Note:** `run_evals.py` still records the account email in new results files (it
  validates `--account`). Redact future results the same way, or change the renderer.
- **Who:** User (requested); Agent (executed).
