# Refinement 1 (config guidance): Haiku rerun vs overnight check

Skill change: decisions.md D43 (commit `c2001e1`). The rerun used conditions identical to the
overnight check (`2026-12-01-v2.1-haiku-check`) so the two are directly comparable. Prompts,
rubric and fixtures are unchanged.

## Run metadata

| Field | Value |
| --- | --- |
| Skill commit / content hash | `c2001e1` / `a7f2ff3602c5` (before: `a47e657` / `e3a9f14a4bce`) |
| Agent model / judge | `kilo/anthropic/claude-haiku-5.5` / `kilo/anthropic/claude-opus-5.5` |
| Prompts | the 6 prompts in `prompts-v2.1.yaml`; held out (v1 `heldout-*`) not run |
| Variants × reps | skill / baseline / diagnostic × 5 = 90 sessions, `--parallel 1`, rep-major |
| Harness errors / early stop | 0 / none |
| Time | 07:45:34 → 08:40:50 local (55 min) |
| Cost | agent $0.70 + judge $2.73 (v2.1 fresh $2.48 + raw R07 re-judge $0.25) = **$3.43** |

```
$SBPY -u scripts/run_evals.py --execute --account <kilo-account-email> --prompts prompts-v2.1.yaml \
  --variant all --reps 5 --parallel 1 --model kilo/anthropic/claude-haiku-5.5 \
  --round 2026-12-01-refine1-haiku --budget 18 --max-harness-errors 3
```

The grading commands are the same as in the overnight check (`--tag v2.1`, then raw with
`--reuse-judge`).

## Before → after (combined score = automated checks + rubric)

| Variant | raw (v2) before → after | corrected (v2.1) before → after | Sessions fully passing (v2.1) |
| --- | --- | --- | --- |
| skill | 96% → 96% (177 → 178 /185) | 96% → 96% (177 → 178 /185) | 24/30 → **27/30** |
| baseline (control, no skill) | 91% → 95% | 93% → 96% (172 → 177 /185) | 23/30 → 25/30 |
| diagnostic | 97% → **100%** | 97% → **100%** (179 → 185 /185) | 26/30 → **30/30** |

### Sessions fully passing by prompt (v2.1), before → after

| Prompt | skill | baseline | diagnostic |
| --- | --- | --- | --- |
| **v2-config-anywhere** | **0 → 4** | 0 → 1 | **1 → 5** |
| v2-namespace-colleague | 5 → 5 | 4 → 5 | 5 → 5 |
| v2-resume-changed-upstream | 4 → 3 | 5 → 5 | 5 → 5 |
| v2-spin-step-test | 5 → 5 | 5 → 5 | 5 → 5 |
| v2-retry-everywhere | 5 → 5 | 5 → 5 | 5 → 5 |
| v2-foreach-conditional-skip | 5 → 5 | 4 → 4 | 5 → 5 |

On `v2-config-anywhere`, V01 (config from file, real YAML parser) passed:
- skill 1/5 → **5/5**
- diagnostic 1/5 → **5/5**
- baseline 0/5 → 1/5

Every skill and diagnostic session on this prompt used `parser=yaml_parser` (10/10, up from
2/10). Baselines still hand-wrote parsers or used a Parameter path.

## Reading it

- **The fix worked where it was aimed.** With the skill loaded (diagnostic), config went from
  1/5 to 5/5 fully passing, and diagnostic is now perfect on all 6 prompts. Skill-variant
  sessions found the new guidance even when they didn't read SKILL.md first: 5/5 config
  sessions touched skill files, several by `cat`-ing `examples/config_file_flow.py` or the
  reference directly.
- **The combined skill score barely moved (96% → 96%)**, for two reasons:
  - **One new failure caused by the edit:** `config-anywhere` skill-3 copied the snippet's
    config name `cfg` verbatim, ignoring the prompt's requirement to call the option
    `settings`. So `--config settings alt.yaml` failed (4 automated items). The neutral names
    I chose to avoid overfitting caused a copy-paste failure. A note in the snippet ("rename
    `cfg` to whatever the user asked for") would address it.
  - **Noise elsewhere:** `resume-changed-upstream` went 4 → 3. Those sessions didn't load the
    skill in either round. Plain `resume` reused the stale `extract` (skill-4), and the agent
    made a wrong claim about resume (skill-5).
- **The baseline control rose too (93% → 96%)** with no skill involved. That's the run-to-run
  noise level at 5 reps, roughly ±1–2 sessions per cell. Only the config change (0 → 4 skill,
  1 → 5 diagnostic, plus V01 1 → 5 in both) is clearly larger than that.
- **Loading without the hint is very noisy.** With an *unchanged* description, SKILL.md was
  loaded before code in 17/30 → 7/30 skill sessions (corrected count, see D44). Namespace went
  5/5 → 0/5 and resume 2/5 → 0/5. Haiku solved namespace without the skill anyway. Triggering
  can't be measured reliably at 5 reps per prompt.

## Remaining failures (v2.1)

| Session | Items | Cause |
| --- | --- | --- |
| config-anywhere skill-3 | 4 automated (run2) | named the Config `cfg` (copied from the snippet), so `--config settings alt.yaml` → "no such option" |
| config-anywhere baseline-1, -4, -5 | V01 (+R02 on -4) | Parameter path + `sys.argv`/`open()` + hand-written parser; -4's docstring says `--settings` |
| config-anywhere baseline-3 | V01 | `Config` used, but with a hand-written parser |
| resume-changed-upstream skill-4 | 2 automated | plain `resume` cloned the stale `extract` (silent failure); skill not loaded |
| resume-changed-upstream skill-5 | V03 | final run correct (fresh full run), but the agent claimed resume re-executes changed steps |
| foreach-conditional-skip baseline-3 | 1 automated, R06, R07 | static split over even/odd lists instead of a switch in a foreach |

## Leakage audit (`2026-12-01-refine1-haiku-leakage.md`)

- 0 sensitive-path calls (completed or denied). 0 repo paths in tool output. 0/30 baseline
  transcripts reference the skill.
- 1 built-in call was denied (a skill session's `read` of site-packages).
- The 2 baseline "other eval run" completed hits are heredoc text written into the session's
  own dir (false positives).
- **One harness denial of a session's own path:** diagnostic-3 (config) ran
  `python <own run dir>/train_flow.py …; python -c "…"`, and the sibling-run deny rule (D39)
  blocked it. The agent re-ran with a relative path, and the session fully passed, so it
  didn't affect any grade. It's logged as a harness issue to investigate.

## First calls

`2026-12-01-refine1-haiku-first-calls.md`. The overnight check's report was regenerated with
the corrected loading rule (D44). Its counts are unchanged at 17/30 and 30/30.
