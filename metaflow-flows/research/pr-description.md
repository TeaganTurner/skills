# PR: Add `metaflow-flows` agent skill (Metaflow 2.19), with research, evals and tooling

> Superseded for the combined PR by [`deployments/research/pr-description.md`](../../deployments/research/pr-description.md). Kept as the metaflow-flows-only draft.

## Summary

Adds the first Outerbounds Agent Skill, `skills/metaflow-flows/`. It helps coding agents write,
run, test and debug Metaflow flows locally. The PR also includes the research it was built
from, a frozen evaluation suite, the eval harness, and a reusable `PROCESS.md` for future
skills.

- **Skill:** `SKILL.md` (10 hard rules, a graph-shape guide, config-file pattern), 10
  references, 13 example files (12 runnable flows plus a pytest suite). All of them are verified against Metaflow 2.19.41
  (`verify_examples.py --docs`: 15/15).
- **Research:** task inventory (29 tasks), notes cited from docs, code and tests, GitHub
  issue pitfalls, verification logs, and a dated decision log (D01–D47).
- **Evals:** v1 (15 tasks + 4 negatives + 3 held-out), v2 (6 silent-failure prompts, each
  with golden and trap solutions), and a v2.1 corrected grading. All are frozen;
  corrections are versioned files, never overrides.
- **Tooling:** a `kilo run` launcher with sandbox isolation, budget stops and parallelism;
  a grader with an LLM judge and check validation; leakage audit; first-call report; and
  raw-vs-corrected comparison.

## Results

Fresh isolated `kilo run` sessions, graded by re-running the produced code plus an Opus judge
on a frozen rubric. A human reviewed every judge FAIL. Combined score = automated checks plus
rubric items passed.

| Eval | Model | With skill | Without skill |
| --- | --- | --- | --- |
| v1: 15 tasks + 4 negatives | Sonnet 5.5 | 100%, trigger 19/19 | 98% |
| v2.1: 6 harder prompts × 5 reps (refinement 1) | Haiku 5.5 | 96% | 96% |
| v2.1 diagnostic: "use the skill" in the prompt | Haiku 5.5 | **100%** (30/30 sessions) | n/a |
| Held-out: 3 unseen prompts × 1 rep | Sonnet 5.5 | 100% | 95% |
| Held-out: 3 unseen prompts × 1 rep | Haiku 5.5 | 85% | 95% |

What the evals showed:

- **Strong models need little help on common tasks.** Gains concentrate in specific gotchas.
- **The targeted refinement worked when the guidance was seen.** On the config prompt (Haiku),
  sessions fully passing went:
  - with skill: 0/5 → 4/5
  - diagnostic: 1/5 → 5/5

  `yaml_parser` usage went from 2/10 to 10/10 sessions, after moving it from a reference file
  into `SKILL.md`. A follow-up rename note fixed a copy-paste failure: all automated checks
  passed in the final config round.
- **Triggering is the main weakness on small models.** Haiku loaded `SKILL.md` before writing
  code in only 7–17 of 30 sessions per round, varying widely between identical runs.
- **No leakage.** Transcript audits across all rounds found 0 accesses to the repo or config
  paths and 0 skill exposure in baseline sessions.

Total eval spend was about $27 (agent + judge), on the Kilo Gateway.

Results: `metaflow-flows/evals/results/`. Start with
`2026-12-01-refine1-haiku-summary.md` and `2026-12-01-final-check-summary.md`.

## Known limitations

See "Known limitations" in `metaflow-flows/README.md`.
- `description` not tuned for triggering
- `@user_step_decorator` guidance is reference-only
- agents sometimes document a nonexistent `--<config-name>` flag
- small samples
- evaluated on Kilo only
- remote and production guidance unexecuted
- eval-author bias
- policy-based (not OS) isolation

## Review guide

1. `skills/metaflow-flows/SKILL.md`, especially the `description` and the hard rules.
2. `metaflow-flows/README.md` (status, results, limitations, how to rerun), the root `README.md` (repo overview) and `PROCESS.md` (general checklist; skill specifics in `metaflow-flows/plan.md`).
3. `metaflow-flows/research/decisions.md`. Entries marked "Agent" were the agent's own calls.
4. Optional: `metaflow-flows/evals/rubric*.md`, `prompts*.yaml`, and the results files.

## Testing

- `python scripts/verify_examples.py --skill metaflow-flows --docs`: 15/15 pass (`metaflow-flows/research/notes/verify-2026-12-01-refine2.txt`).
- `python scripts/grade.py --skill metaflow-flows --validate --prompts prompts-v2.yaml` and `prompts-v2.1.yaml`:
  all checks discriminate (golden passes, trap fails).

## Not in this PR

- In-depth remote compute or deployment (planned as a separate skill).
- Tuning the skill `description` for triggering (next refinement candidate).
