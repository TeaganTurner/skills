# ob-skills

Open-source [Agent Skills](https://agentskills.io) from Outerbounds for working with
[Metaflow](https://metaflow.org).

| Skill | Status | Targets | What it does |
| --- | --- | --- | --- |
| [`metaflow-flows`](skills/metaflow-flows/) | v1, evaluated | Metaflow 2.19 | Write, run, test and debug Metaflow flows locally |

## Install

Each skill is a self-contained folder in the portable Agent Skills format: `SKILL.md` with
`name` and `description` frontmatter, plus `references/` and `examples/`. Copy or symlink it
into your agent's skills directory:

```bash
# Claude Code (user-wide)
ln -s "$PWD/skills/metaflow-flows" ~/.claude/skills/metaflow-flows

# Kilo (project)
mkdir -p .kilo/skills && ln -s "$PWD/skills/metaflow-flows" .kilo/skills/metaflow-flows
```

The agent loads the skill when a task mentions Metaflow, `FlowSpec`, `@step` and so on.
Smaller models don't always load it on their own (see Known limitations). If yours doesn't,
say "use the metaflow-flows skill" in the prompt.

## What `metaflow-flows` covers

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

Every file in `skills/metaflow-flows/examples/` is a complete flow that runs against Metaflow
2.19.41. Complete flows in `SKILL.md` are checked by `scripts/verify_examples.py --skill metaflow-flows --docs`.

## Results (summary)

Fresh headless `kilo run` sessions, each in an isolated sandbox, with and without the skill
installed. Graded by automated checks (re-running the produced flow and asserting on
artifacts), plus an LLM judge (`claude-opus-5.5`) scoring a frozen rubric. A human reviewed
every judge FAIL. Full write-ups are in [`metaflow-flows/evals/results/`](metaflow-flows/evals/results/).
Decisions are in [`metaflow-flows/research/decisions.md`](metaflow-flows/research/decisions.md).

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
([summary](metaflow-flows/evals/results/2026-12-01-refine1-haiku-summary.md)).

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

## Repository layout

```
skills/<name>/          published skills only: SKILL.md, references/, examples/
<name>/                 everything used to build and evaluate skill <name> (never published)
  plan.md               original plan and eval rules
  research/             task inventory, source-cited notes, verification logs, decisions.md
  evals/                prompts*.yaml, rubric*.md (frozen sets; versioned corrections such as
                        *-v2.1 sit beside the originals), fixtures*/ (with grader-only
                        _grader/, _golden/, _trap/), results/ (per-round results, comparisons,
                        leakage audits, first-call reports)
scripts/                shared tooling; every script takes --skill <name>
PROCESS.md              reusable checklist for building the next skill
sources/                upstream clones used for research (gitignored)
```

Today `<name>` is `metaflow-flows`: [`skills/metaflow-flows/`](skills/metaflow-flows/) and
[`metaflow-flows/`](metaflow-flows/).

Scripts (all require `--skill <name>`):

- `verify_examples.py`: runs every example in `skills/<name>/examples/` and checks the flows
  embedded in its markdown
- `run_evals.py`: launches `kilo run` sessions in a sandbox outside the repo; parallel or
  sequential, with budget and harness-error stops
- `grade.py`: frozen automated checks plus an LLM judge; `--validate` proves the checks pass
  the golden solutions and fail the trap solutions
- `compare_grades.py`, `audit_leakage.py`, `skill_load_report.py`: raw vs corrected
  comparisons, transcript leakage audit, and the first tool calls of each with-skill session

## Reproducing

```bash
# Example verification (needs metaflow 2.19.41; an editable sources/metaflow or the PyPI wheel)
python scripts/verify_examples.py --skill metaflow-flows --docs

# Eval sandbox (outside the repo) and a dry run of a round
python -m venv "$TMPDIR/mf-skill-sandbox/venv"
"$TMPDIR/mf-skill-sandbox/venv/bin/pip" install metaflow==2.19.41 pytest
"$TMPDIR/mf-skill-sandbox/venv/bin/python" scripts/run_evals.py --skill metaflow-flows --prompts prompts-v2.1.yaml --variant all --reps 5
```

Launching sessions requires `--execute --account <kilo email>`, and it bills that Kilo
account. Results in this repo cost about $27 in total (agent + judge).

## License

BSD 2-Clause. See [LICENSE](LICENSE).
