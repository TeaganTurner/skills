# metaflow-flows: build and evaluation workspace

This folder holds everything used to **build and evaluate** the `metaflow-flows` skill.
The published skill itself lives in [`../skills/metaflow-flows/`](../skills/metaflow-flows/),
and nothing in this folder is shipped with it.

**Status: v1, evaluated.** Targets Metaflow 2.19 (researched and verified against 2.19.41).
The skill was last changed in refinement 2 (skill content hash `e46d1197b868`).

## Where to start

| If you want to… | Read |
| --- | --- |
| Know what the skill does and how well it works | this README (Coverage, Results, Known limitations) |
| See the latest results | [`evals/results/2026-12-01-final-check-summary.md`](evals/results/2026-12-01-final-check-summary.md) and [`evals/results/2026-12-01-refine1-haiku-summary.md`](evals/results/2026-12-01-refine1-haiku-summary.md) |
| Understand why things are the way they are | [`research/decisions.md`](research/decisions.md) (dated log, D01–D50) |
| See the plan, eval rules and how this skill adapts the shared process | [`plan.md`](plan.md) ("Eval rules", "Process adaptations") |
| Review the PR | [`research/pr-description.md`](research/pr-description.md) |

## What's in this folder

```
metaflow-flows/
  README.md          this file
  plan.md            original plan, decisions, eval rules, Process adaptations
  sources/           upstream clones: metaflow @ 2551e21, metaflow-docs @ 1d02321 (gitignored)
  .venv/             editable install of sources/metaflow + pytest (gitignored)
  research/
    task-inventory.md      29 user tasks with priority, pitfalls, evidence
    notes/                 docs-task-map, code-ground-truth, github-pitfalls, environment,
                           verify-log + saved verify_examples outputs
    decisions.md           dated decision log
    pr-description.md      PR description draft
  evals/
    prompts.yaml, rubric.md           v1: 15 tasks, 4 negatives, 3 held-out (frozen)
    prompts-v2.yaml, rubric-v2.md     v2: 6 silent-failure prompts (frozen, raw grading)
    prompts-v2.1.yaml, rubric-v2.1.md v2.1: corrected grading of v2 (D38)
    fixtures/, fixtures-v2/           inputs; grader-only _grader/, _golden/, _trap/
    results/                          per-round reports, grades, comparisons, audits
```

Generated results files and old verification logs record the paths in use when they were
produced (`evals/metaflow-flows/…`, `research/metaflow-flows/…`, `sources/…`). D49 and D50
map those old paths to the current ones. Personal paths and the billing account in those
files are redacted to `$TMPDIR`, `<repo>`, `~` and `<kilo-account-email>` (D51). Nothing else
was changed.

## Coverage

**In depth:** writing flows and running and testing them locally.
- **Graph shapes:** linear, branch/join, foreach, nested foreach, conditional switches,
  recursion.
- **Data:** artifacts and `merge_artifacts`.
- **Inputs:** `Parameter`, `Config` (YAML/JSON/TOML), `IncludeFile`.
- **Decorators:** `@retry` / `@catch` / `@timeout` / `@exit_hook`, `@resources`,
  `@pypi` / `@conda`, `@card`.
- **Inspecting and testing:** the Client API and namespaces, the Runner API and pytest,
  `resume`, `spin`.
- **Composition:** custom step decorators and mutators.

**Briefly:** remote compute (`@kubernetes` / `@batch`), deployment (Argo, Step Functions),
`@schedule`, `@trigger`, `@project`. These are pointers only; a later skill will cover them
in depth.

Every file in [`skills/metaflow-flows/examples/`](../skills/metaflow-flows/examples/) is a complete flow that runs against Metaflow
2.19.41. Complete flows in `SKILL.md` are checked by `scripts/verify_examples.py --skill metaflow-flows --docs`.

## Results (summary)

Fresh headless `kilo run` sessions, each in an isolated sandbox, with and without the skill
installed. Graded by automated checks (re-running the produced flow and asserting on
artifacts), plus an LLM judge (`claude-opus-5.5`) scoring a frozen rubric. A human reviewed
every judge FAIL. Full write-ups are in [`evals/results/`](evals/results/).
Decisions are in [`research/decisions.md`](research/decisions.md).

| Eval | Model | With skill | Without skill |
| --- | --- | --- | --- |
| v1: 15 common tasks + 4 should-not-trigger | Sonnet 5.5 | 100% (trigger 19/19) | 98% |
| v2.1: 6 harder prompts, 5 reps (refinement 1) | Haiku 5.5 | 96% | 96% |
| v2.1 diagnostic (prompt says "use the skill"), refinement 1 | Haiku 5.5 | **100%** | n/a |
| Held-out: 3 unseen prompts, 1 rep | Sonnet 5.5 | 100% | 95% |
| Held-out: 3 unseen prompts, 1 rep | Haiku 5.5 | 85% | 95% |

Percentages are the combined score (automated checks + rubric items passed). The v2.1 rows
come from the last full v2.1 round (refinement 1; the final version only adds a rename note and was
re-checked on the config prompt alone)
([summary](evals/results/2026-12-01-refine1-haiku-summary.md)).

## Known limitations

These are measured, not guessed. See the linked results.

- **Strong models barely need it for common tasks.** Sonnet 5.5 writes correct Metaflow for
  most standard and "harder" prompts without the skill. The measured gains are small and
  concentrated in specific gotchas (config parsing, list Parameters, catch handling).
- **Smaller models often don't load the skill.** With the unchanged description, Haiku 5.5
  read `SKILL.md` before writing code in 7–17 of 30 sessions per round. It depends heavily on
  the prompt (0/5 on a `spin` task), and it varied a lot between identical rounds. When
  loading is forced (diagnostic variant) it reaches 100% on the v2.1 set. The `description`
  hasn't been tuned for triggering yet.
- **Guidance that lives only in `references/` is often missed.** Agents mostly act on
  `SKILL.md`. Two confirmed cases:
  - The built-in `yaml_parser` used to be reference-only, and agents hand-wrote YAML
    parsers. It's now fixed by putting it in `SKILL.md`.
  - `@user_step_decorator` is still reference-only. A held-out Haiku session that loaded the
    skill wrote a plain wrapper instead.
- **Config docstrings.** Agents sometimes document a nonexistent `--<config-name>` flag (e.g.
  `--settings`) instead of `--config <name> <file>`, even after the config guidance was
  added (3/10 skill sessions in the last round).
- **Small samples.** 5 reps per cell gives run-to-run noise of about ±1–2 sessions, and the
  held-out check had 1 rep per cell. Treat differences below that as noise.
- **Evaluated on Kilo only.** Claude Code and other harnesses load the same format, but
  triggering there is untested.
- **Remote and production are untested.** The remote and deployment guidance was never
  executed (no cloud stack was used) and is checked only for syntax.
- **Pinned to Metaflow 2.19.41.** Several features need ≥ 2.13–2.19. The skill notes the
  minimum versions.
- **Eval-author bias.** The same agent wrote the skill, the v2 prompts and the held-out
  prompts. The held-out set guards against overfitting to round results, not against
  author knowledge.
- **Isolation is policy-based.** The eval sandbox uses Kilo permission rules (a bash
  deny-list and external-directory rules), not an OS sandbox. Transcript audits found no
  leakage, but Python code could still reach files or the network.

## How to rerun

All commands run from the repo root. The shared scripts take `--skill metaflow-flows`.

```bash
# 0. Sources and verification venv (gitignored, inside this folder)
git clone https://github.com/Netflix/metaflow metaflow-flows/sources/metaflow
git -C metaflow-flows/sources/metaflow checkout 2551e21
git clone https://github.com/Netflix/metaflow-docs metaflow-flows/sources/metaflow-docs
uv venv metaflow-flows/.venv --python 3.13
uv pip install --python metaflow-flows/.venv/bin/python -e metaflow-flows/sources/metaflow pytest

# 1. Verify every example and doc snippet (expect 15 checked, 0 failed;
#    latest saved output: research/notes/verify-2026-12-01-handoff.txt)
metaflow-flows/.venv/bin/python scripts/verify_examples.py --skill metaflow-flows --docs

# 2. Eval sandbox outside the repo (PyPI metaflow, so nothing points back into the repo)
python3 -m venv "$TMPDIR/mf-skill-sandbox/venv"
"$TMPDIR/mf-skill-sandbox/venv/bin/pip" install metaflow==2.19.41 pytest
SBPY="$TMPDIR/mf-skill-sandbox/venv/bin/python"

# 3. Prove the frozen checks discriminate (golden passes, trap fails)
$SBPY scripts/grade.py --skill metaflow-flows --validate --prompts prompts-v2.1.yaml

# 4. Dry run of a round (add --execute --account <kilo email> to launch; this bills that account)
$SBPY scripts/run_evals.py --skill metaflow-flows --prompts prompts-v2.1.yaml \
  --variant all --reps 5 --parallel 1 --model kilo/anthropic/claude-haiku-5.5 --round <name>

# 5. Grade, audit, report
$SBPY scripts/grade.py --skill metaflow-flows --round <name> --prompts prompts-v2.1.yaml --tag v2.1
$SBPY scripts/audit_leakage.py --skill metaflow-flows --rounds <name> --out metaflow-flows/evals/results/<name>-leakage
$SBPY scripts/skill_load_report.py --skill metaflow-flows --round <name> --out metaflow-flows/evals/results/<name>-first-calls.md
```

The eval harness is the Kilo CLI (`kilo run`). The launcher looks for `kilo` on `PATH`, then
the copy bundled with Kilo.app, or the `KILO_BIN` override. The evals in this folder cost
about $27 in total (agent + judge).
