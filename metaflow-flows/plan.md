# Plan: `metaflow-flows` Agent Skill (Outerbounds skill #1)

## Goal

Ship an open-source Agent Skill that makes coding agents reliably write correct,
idiomatic Metaflow flows. Build it with a repeatable process (gather, draft, verify,
eval in a fresh session, refine), documented so later Outerbounds skills can reuse it.

## Context (verified)

- Repo `ob-skills` contains only LICENSE (BSD-2, Outerbounds), `.gitignore` and `.kilo/`.
  `metaflow-flows/sources/`, `.venv/` and `.metaflow/` are gitignored.
- `metaflow-flows/sources/metaflow` is Metaflow `2.19.41` (Apache-2.0). Knowledge sources:
  `metaflow/tutorials/00-08`, `test/core/graphs` + `test/core/tests` (supported DAG shapes),
  `test/unit` (configs, mutators, spin, serializers, conditionals), `flowspec.py`,
  `parameters.py`, `user_configs/`, `user_decorators/`, `runner/`, `client/`.
- `metaflow-flows/sources/metaflow-docs/docs` covers `metaflow/` (basics incl. conditionals and recursion,
  spin, composing-flows, configuring-flows), `scaling/`, `production/`, and `api/`
  (decorator, Client, Runner and Deployer reference). The docs repo has no LICENSE file.
- `metaflow-flows/sources/metaflow/AGENTS.md` is contributor PR policy. It doesn't apply because we
  only read the sources.
- Tooling: `uv`, `conda`, python3 3.13, and `claude` CLI at `~/.local/bin`. The `kilo` CLI
  isn't on PATH.

## Decisions

1. **Scope**: deep coverage of authoring and of running/testing locally: linear, branch/join,
   foreach, nested foreach, conditional (`condition=`), recursion, Parameters, Config,
   IncludeFile, artifacts and `merge_artifacts`, `current`, @card, @retry/@catch/@timeout,
   @resources, @pypi/@conda, Client API, Runner API, `resume`, spin. Short reference
   files only for @kubernetes/@batch, deploy (Argo/Step Functions), @schedule, @trigger,
   @trigger_on_finish, @project. A later skill will go deep on those.
2. **Format**: portable Agent Skills format. `SKILL.md` frontmatter has only `name` and
   `description`, plus progressive-disclosure `references/` and `examples/`. No
   harness-specific features. Keep SKILL.md under about 500 lines and push detail into
   references.
3. **Layout** (all committed):
   ```
   skills/metaflow-flows/{SKILL.md, references/*.md, examples/*.py}
   metaflow-flows/plan.md   (this file; moved here in D49)
   metaflow-flows/research/{task-inventory.md, notes/*.md}
   metaflow-flows/evals/{prompts.yaml, rubric.md, results/<date>-round<N>.md}
   scripts/{verify_examples.*, run_evals.*, grade.*}
   PROCESS.md  README.md
   ```
4. **Verification env**: gitignored `metaflow-flows/.venv` via `uv venv` + `uv pip install -e metaflow-flows/sources/metaflow`.
   Local examples run end to end, with artifacts asserted via the Client API on the local
   metadata/datastore. @pypi/@conda examples run with `--environment=pypi` if micromamba
   is available, and are lint-only (`show`/`check`) otherwise. Remote and deploy snippets
   are checked with `show` only. No cloud credentials.
5. **Evals**: about 15 task prompts plus about 4 negative prompts (e.g. an Airflow DAG,
   a plain pandas script). Each runs in a fresh temp dir outside the repo via headless
   `kilo run` (changed from `claude -p` at the user's request, 2026-11-30), once with the
   skill copied into `<tmp>/.kilo/skills/metaflow-flows` and once without as a baseline.
   Global Kilo config is isolated via an empty `XDG_CONFIG_HOME`, and eval permissions come
   from `KILO_CONFIG_CONTENT` (see `scripts/run_evals.py`). Grading has three parts:
   (a) automated: the flow runs in `.venv`, and the expected artifacts and graph shape show
   up via the Client API; (b) an idiom rubric scored by an LLM judge, with a human
   reviewing every failure; (c) trigger accuracy from the transcript.
   **Pass bar**: 100% of with-skill outputs run, rubric at least 90%, with-skill beats
   baseline, trigger accuracy at least 90%. Stop after two consecutive passing rounds.
6. **Task inventory**: built from the docs ToC and tutorials, the test graphs,
   `metaflow/tutorials`, and Netflix/metaflow GitHub issues and discussions (`gh search`,
   read-only). Ranked, 20-30 tasks. **Human review gate** before drafting.
7. **Source precedence and licensing**: where the docs and the code disagree, the code
   wins, and the conflict gets logged in the notes. Examples are written fresh, not copied
   from the docs. Any adapted Apache-2.0 code from metaflow is attributed. Every claim in
   the research notes cites a source path.

## Eval rules

Added 2026-11-30 at the user's request, before round 1. These apply to every eval round.
Each change to these rules is logged in `metaflow-flows/research/decisions.md`.

1. **Held-out prompts.** The 3 prompts marked `held_out: true` in
   `metaflow-flows/evals/prompts.yaml` (`heldout-includefile`, `heldout-timeout`,
   `heldout-step-decorator`) are excluded from every refinement round. They run only in the
   final check (`run_evals.py --include-held-out`), after the pass bar is met. Their outputs
   aren't inspected before then, and the skill isn't edited based on them.
2. **Frozen grading.** The prompts, automated checks and rubric ids in `prompts.yaml`, and
   the rubric items in `rubric.md`, were frozen at the commit that introduced this
   section. `scripts/grade.py` applies them exactly as written: no re-interpretation, no
   partial credit, no per-round edits. If a check turns out to be wrong, the fix is a new
   dated entry in `decisions.md`, and every earlier round gets re-graded with the corrected
   check so rounds stay comparable.
3. **Harness failures are eval bugs.** A failure caused by the harness is logged as an
   **eval bug**, not a skill failure. That covers denied permissions, sandbox or tool
   restrictions, timeouts caused by the harness, a missing package in `.venv`, or a grader
   defect. It's excluded from the pass-bar math, fixed in the harness, and the affected runs
   are re-run. Each eval bug is listed in the round's results file.
4. **Stop after each round.** After every round: grade it, write the results file, show
   the summary to the user, and wait for approval before refining the skill or starting the
   next round.
5. **Results files.** `metaflow-flows/evals/results/<date>-<round>.md` records:
   - the skill commit (and skill content hash) and the model
   - prompts run, prompts held out, and variants and reps
   - the exact launch command (invocation, `kilo run` template, environment overrides)
   - cost (per session from Kilo `step_finish` events, plus the round total) and wall time
   - the summary table: per prompt and variant, the session outcome, automated checks,
     rubric score, trigger, cost and time; then totals against the pass bar
   - eval bugs and human-review notes
6. **Eval sets.** v1 (`prompts.yaml` + `rubric.md` + `fixtures/`) stays frozen as it was in
   round 1. v2 (`prompts-v2.yaml` + `rubric-v2.md` + `fixtures-v2/`, decisions.md D29) has
   harder prompts aimed at knowledge the skill holds. It runs with 3 reps per variant on
   `claude-sonnet-5.5` and `claude-haiku-5.5`, one round per model. Before a set is
   frozen, every prompt in it must pass `grade.py --validate`: the golden solution passes
   and the trap solution fails.
7. **Leakage audit after every round.** Run `scripts/audit_leakage.py`, and include the
   per-variant counts in the round's results. Any completed sensitive-path access, or any
   baseline exposure to skill content, invalidates the affected sessions (eval bug, re-run).
8. **Parallel launch.** Rounds run with `run_evals.py --parallel N` (default 6), with
   per-session sibling isolation (decisions.md D39).
9. **Corrections are versioned, never overrides.** When a frozen check or rubric item is
   wrong, add a new versioned file (for example `rubric-v2.1.md`) that documents why. Re-grade
   every affected session under both versions, and report raw and corrected numbers side by
   side.

## Process adaptations

How this skill applies the repo-wide `PROCESS.md`. Moved here from `PROCESS.md` in D50 so
the general checklist stays skill-neutral. Decision numbers refer to `research/decisions.md`.

| PROCESS phase | Adaptation for `metaflow-flows` |
| --- | --- |
| 0 Setup | **Sources:** `metaflow-flows/sources/metaflow` (Netflix/metaflow @ `2551e21`, 2.19.41) and `metaflow-flows/sources/metaflow-docs` (@ `1d02321`). **Venv:** `metaflow-flows/.venv`, an editable install of that clone plus pytest. |
| 1 Gather | **Ground truth:** `metaflow/lint.py` and `graph.py` (graph rules, exact linter messages), `test/core/graphs` (supported shapes), `test/unit` (configs, mutators, spin, inheritance). **Issues:** read-only `gh search` on Netflix/metaflow; most Q&A happens on Slack, so counts are a lower bound. |
| 2 Draft | **`SKILL.md` contents:** a minimal flow, 10 hard rules, a graph-shape table and the "Settings from a config file" section. **Brief only, never executed:** remote compute and production. **Lessons:** put must-do guidance in `SKILL.md` (D42, D47); placeholder names plus a rename note (D44, D45). |
| 3 Verify | **Examples:** each flow is run with `run` and its expectations are checked through the Client API. **`@pypi`:** really resolved via `--environment=pypi` (micromamba auto-installs). **Doc snippets:** linted with `show`. NBRunner snippets are skipped because they need Jupyter (D14). |
| 4 Eval design | **Sets:** v1 (`prompts.yaml`) has 15 tasks + 4 negatives + 3 held-out. v2 (`prompts-v2.yaml`) has 6 silent-failure prompts. v2.1 corrects the v2 grading (D38). **Origin of v2:** v1 didn't discriminate on Sonnet (100% vs 98%, D28/D29). **Rubric lesson:** v2's R07 penalized the pass-through step that Metaflow requires (D38). |
| 5 Harness | **Harness:** Kilo CLI `kilo run --pure --auto --format json`. **Isolation:** empty `XDG_CONFIG_HOME`; permissions via `KILO_CONFIG_CONTENT`; a bash deny-list (D32/D33); `external_directory` allowing both `/var` and `/private/var` spellings with launch at `realpath` (D45); a sibling-run deny (D39). **Skill delivery:** copied to `<run>/.kilo/skills/metaflow-flows/`, checked with `kilo debug skill`. **Sandbox:** `$TMPDIR/mf-skill-sandbox` with a PyPI `metaflow==2.19.41` venv. **Junk:** `.DS_Store` is excluded from the copy and the hash (D49). |
| 6 Rounds | **Models:** `claude-sonnet-5.5` and `claude-haiku-5.5` (D30), judged by `claude-opus-5.5`. **Account:** the Kilo Gateway account in `--account`. **Concurrency:** sequential (`--parallel 1`) for comparable before/after rounds; parallel for the held-out runs (D39). |
| 7 Refine | **Refinement 1:** config guidance (D43). **Refinement 2:** rename note (D45). One change per round, compared on Haiku under identical conditions. |
| 8 Final check | **Held-out:** run once on Haiku and Sonnet (D47); now spent. |
| Costs | **Per session:** Haiku about $0.008, Sonnet about $0.10–0.25, Opus judge about $0.03. **Per round:** a 90-session Haiku round costs about $3.30 judged. **Total:** about $27. |

## Tasks

### Phase 0: Setup
1. Create the layout dirs and a `README.md` stub covering purpose, install (copy or
   symlink `skills/metaflow-flows` into `~/.claude/skills/` or `.kilo/skills/`), and
   license.
2. Build `metaflow-flows/.venv` (uv, editable `metaflow-flows/sources/metaflow`). Run `python metaflow-flows/sources/metaflow/metaflow/tutorials/00-helloworld/helloworld.py run`
   to smoke-test it. Record whether micromamba is available.

### Phase 1: Gather
3. Write `metaflow-flows/research/task-inventory.md` with 20-30 tasks phrased as user
   requests ("fan out over a list of files and aggregate", "make the learning rate a CLI
   param", "rerun from a failed step", ...). Each task gets a priority, the relevant
   sources and known pitfalls (from GitHub issues).
4. **STOP for the user review gate** on the inventory.
5. For each task, write `notes/<topic>.md` covering the canonical API, minimal correct
   pattern, pitfalls/error messages, version notes, and source paths. Mine the test
   graphs for edge cases (e.g. join semantics, foreach inputs, conditional joins,
   `merge_artifacts` exclude rules, Config vs Parameter timing).

### Phase 2: Draft
6. Write `SKILL.md`:
   - `description`: covers what plus when, and names trigger terms (Metaflow, FlowSpec,
     @step, flow, foreach, Runner...). Explicitly exclude other orchestrators.
   - Body: core mental model (steps, artifacts, `self.next`), a decision table for
     DAG patterns, a hard-rules/pitfalls list, run/test commands, and an index of
     references and examples with when-to-read guidance.
7. Write `references/` (e.g. `dag-patterns.md`, `parameters-and-configs.md`,
   `artifacts-and-data.md`, `failure-handling.md`, `dependencies.md`,
   `client-and-runner.md`, `cards.md`, `testing-and-debugging.md`, and the short
   `remote-compute.md`, `production.md`).
8. Write `examples/`: one small runnable flow per core pattern (linear, branch, foreach,
   nested foreach, conditional, recursion, params+config, retry/catch, card, pypi, and a
   Runner-based test). Each example declares the artifacts it expects, for the verifier.

### Phase 3: Verify
9. Implement `scripts/verify_examples` according to decision 4. Make every example pass.
   Code snippets in SKILL.md and references also get extracted and lint-checked
   (`show`) where they're complete flows.

### Phase 4: Eval
10. Write `metaflow-flows/evals/prompts.yaml` (task prompts with the expected artifacts
    and graph shape, plus negative prompts) and `rubric.md`.
11. Implement `scripts/run_evals` (temp dir per run, with-skill and baseline variants,
    capture transcript and files) and `scripts/grade` (run the produced flow, check
    via Client, LLM-judge rubric, detect triggers).
12. Run round 1 and write `results/<date>-round1.md`. Manual Kilo spot-check.

### Phase 5: Refine
13. Triage each failure into one of: description/trigger, missing knowledge, misleading
    guidance, or eval bug. Fix it, re-verify the examples, re-run evals. Repeat until two
    consecutive rounds meet the pass bar.
14. Write `PROCESS.md` as the generalized, reusable checklist for the next Outerbounds
    skill (inputs, review gates, scripts, pass bar), including lessons learned.

## Risks
- Docs/code drift (e.g. spin with conditionals is documented as limited): code wins, and
  the skill states the limitation.
- LLM-judge bias: a human reviews all failures, and the rubric items are kept concrete.
- Eval variance: run each prompt at least 2 times per variant if results flip between rounds.
- Local runs leave `.metaflow/` state. Eval temp dirs isolate it, and the verifier uses
  its own `METAFLOW_DATASTORE_SYSROOT_LOCAL`.
- Remote and production guidance is never executed, so keep it minimal and quote API
  signatures from the code.

## Out of scope
- Deep remote compute and production deployment (a future skill).
- Changes to `metaflow-flows/sources/` or upstream contributions.
- Outerbounds-platform-specific features.
