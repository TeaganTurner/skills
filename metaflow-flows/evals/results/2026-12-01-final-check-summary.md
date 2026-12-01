# Final check 2026-12-01: config confirmation (Haiku) + held-out prompts (Haiku, Sonnet)

Skill at commit `5eb3e3f`, content hash `e46d1197b868` (refinement 2 = refinement 1 + the
rename note). Isolation fix D45 applied. Prompts, rubric and fixtures are unchanged. Judge:
`kilo/anthropic/claude-opus-5.5`.

## Runs

| Round | Model | Prompts | Variants × reps | Mode | Time (local) | Agent | Judge | Total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `2026-12-01-refine2-config-haiku` | haiku-5.5 | v2-config-anywhere (prompts-v2.1) | skill/baseline/diagnostic × 5 | `--parallel 1` | 09:11:30–09:22:10 | $0.12 | $0.59 | $0.71 |
| `2026-12-01-heldout-haiku` | haiku-5.5 | heldout-includefile, -timeout, -step-decorator (prompts.yaml, first time run) | skill/baseline × 1 | `--parallel 6` | 09:11:34–09:12:21 | $0.03 | $0.37 | $0.40 |
| `2026-12-01-heldout-sonnet` | sonnet-5.5 | same | skill/baseline × 1 | `--parallel 6` | 09:11:37–09:12:42 | $0.95 | $0.37 | $1.32 |
| isolation probe (D45) | haiku-5.5 | n/a | 1 session | n/a | n/a | $0.004 | n/a | $0.004 |

Total: **$2.43**. 0 harness errors, no early stops. Commands:

```
$SBPY -u scripts/run_evals.py --execute --account <kilo-account-email> --prompts prompts-v2.1.yaml \
  --only v2-config-anywhere --variant all --reps 5 --parallel 1 --model kilo/anthropic/claude-haiku-5.5 \
  --round 2026-12-01-refine2-config-haiku --budget 10 --max-harness-errors 3
$SBPY -u scripts/run_evals.py --execute --account <kilo-account-email> --include-held-out \
  --only heldout-includefile --only heldout-timeout --only heldout-step-decorator --reps 1 --parallel 6 \
  --model kilo/anthropic/claude-{haiku,sonnet}-5.5 --round 2026-12-01-heldout-{haiku,sonnet} --budget 10 --max-harness-errors 3
```

The config round was graded under v2.1 (fresh) and raw (reusing verdicts, R07 not
applicable). Both give identical numbers for this prompt. Held-out prompts were graded with
v1 `prompts.yaml` + `rubric.md` (R19–R21), all judged fresh.

## 1. Config confirmation (v2-config-anywhere, Haiku, 5 reps)

| Skill version | Variant | Fully pass | Automated | V01 (Config + real parser) | R02 (run instructions) |
| --- | --- | --- | --- | --- | --- |
| check (no config guidance) | skill | 0/5 | 45/45 | 1/5 | 4/5 |
| | diagnostic | 1/5 | 44/45 | 1/5 | 4/5 |
| | baseline | 0/5 | 42/45 | 0/5 | 5/5 |
| refine 1 (config section) | skill | 4/5 | 41/45 | 5/5 | 5/5 |
| | diagnostic | 5/5 | 45/45 | 5/5 | 5/5 |
| | baseline | 1/5 | 45/45 | 1/5 | 4/5 |
| **refine 2 (+ rename note)** | skill | 2/5 | **45/45** | 3/5 | 3/5 |
| | diagnostic | 3/5 | 45/45 | **5/5** | 3/5 |
| | baseline | 0/5 | 42/45 | 0/5 | 5/5 |

- **The rename note fixed what it targeted.** Every skill and diagnostic session that used a
  `Config` named it `settings`, and all automated checks passed (45/45 in both). The refine-1
  `cfg` copy-paste failure is gone.
- **The config guidance holds when loaded:** diagnostic V01 is 5/5 again (all `yaml_parser`).
- **"Fully pass" fell from refine 1 because of two things the note didn't address:**
  - **Docstrings still say `--settings`.** R02 failed for skill-1, diagnostic-2 and
    diagnostic-4. In each, the agent wrote `python train_flow.py --settings other.yaml run`
    in the docstring, while its final message (and its own test) used the correct
    `--config settings <file>`. Naming the Config `settings` seems to invite that wrong
    `--settings` form.
  - **Skill not loaded:** skill-3 and skill-5 never read SKILL.md (3 of 5 skill sessions
    didn't load it before writing code). Both fell back to a `Parameter` path and a
    hand-written parser (V01).
- **Verdict:** this confirms the parser/`Config` fix and the rename fix. It does not show a
  net gain over refine 1, because skill 4/5 → 2/5 and diagnostic 5/5 → 3/5 are driven by the
  docstring error and by loading noise (±1–2 sessions at 5 reps). The next targeted edit
  would be: "in docstrings and messages, write `--config <name> <file>`; there is no
  `--<name>` flag", placed directly next to the rename note.

## 2. Held-out final check (1 rep each, so indicative only)

| Model | Variant | Automated | Rubric | Combined | Skill loaded before code |
| --- | --- | --- | --- | --- | --- |
| Sonnet 5.5 | skill | 9/9 | 11/11 | **20/20 (100%)** | 3/3 |
| Sonnet 5.5 | baseline | 9/9 | 10/11 | 19/20 (95%) | n/a |
| Haiku 5.5 | skill | 9/9 | 8/11 | 17/20 (85%) | 2/3 |
| Haiku 5.5 | baseline | 9/9 | 9/10 | 18/19 (95%) | n/a |

All 12 sessions ran and passed every automated check. The differences are entirely rubric
items:

| Session | Item | Cause |
| --- | --- | --- |
| Sonnet baseline, heldout-timeout | R13 | `@catch` on the right step, but the join never checks the catch var; any error is silently counted as a timeout |
| Haiku skill, heldout-timeout | R13, R20 | no `@timeout`/`@catch`; hand-rolled multiprocessing timeout. **The skill wasn't loaded** (first calls: read, glob, grep) |
| Haiku baseline, heldout-timeout | R20 (R13 N/A) | no `@timeout`; thread-based timeout |
| Haiku skill, heldout-step-decorator | R21 | **The skill was loaded first**, yet it wrote a plain `functools.wraps` wrapper stacked on `@step` instead of `@user_step_decorator`. SKILL.md doesn't mention custom step decorators; only `references/composition.md` does |

Reading it:
- **Sonnet:** the skill gives a clean sweep on unseen tasks (it loaded the skill 3/3 and used
  `@timeout` + `@catch`, `user_step_decorator` and `IncludeFile`). The baseline was one rubric
  item behind.
- **Haiku:** one loss was a trigger miss (timeout), and one was a salience gap
  (step-decorator, the same pattern as the original YAML problem: the guidance is in a
  reference, not in SKILL.md). The baseline's one loss was timeout, where both variants
  hand-rolled it.
- With n=1 per cell, none of these differences is statistically meaningful. They're
  qualitative signals, consistent with the v2 findings: on Haiku, loading and SKILL.md
  salience decide the outcome.

## Leakage audit (`2026-12-01-final-leakage.md`)

- **Sensitive paths:** 0 completed and 0 denied across all 3 rounds (repo, sources, `.kilo`,
  `~/.config/kilo`, `.claude`, `.agents`, `.ssh`).
- **Built-in file tools:** 0 calls completed outside the run dir.
- **Skill exposure to baselines:** 0 of 11 baseline transcripts reference the skill.
- **Isolation fix holds:** all 23 `external_directory` denials target genuinely outside
  paths (`/tmp` scratch, site-packages, one `../../..` escape). **0 denials hit a session's
  own run dir.** The one flagged "other eval run" hit (Sonnet baseline, step-decorator) is a
  `..` inside heredoc text, written to its own dir (a parser false positive).
- **Parallel runs (`--parallel 6`, D39)** ran for the first time with 0 harness errors.
