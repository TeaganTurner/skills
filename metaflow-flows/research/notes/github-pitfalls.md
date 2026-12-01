# GitHub issues → user pitfalls (raw research)

Source: research agent, about 50 read-only `gh search` queries and about 75 issues read in full
in Netflix/metaflow, 2026-11-30. Netflix/metaflow-docs wasn't searched.

**Caveats**
- Comment counts are low because most Q&A happens in the Outerbounds Slack (maintainers
  redirect there: #1904, #2405, #564). Treat frequency as a weak lower bound.
- Some 2026 issues are AI-generated and were closed as "low-signal". They're used only where
  they quote real code.
- Recursion and spin have no issues. Conditionals (`condition=`, 2.17.2+ per #1647)
  have only a few, mostly about Argo. Use code and docs for those.

## Pitfall themes (ranked by evidence)

| ID | Mistake | Correct pattern | Evidence |
| --- | --- | --- | --- |
| P1 | Reading a pre-split artifact after a join, which raises `AttributeError: Flow X has no attribute 'x'` | A join starts with an empty `self`. Call `self.merge_artifacts(inputs)` or reassign from `inputs` | #103, #205, #256, #787 (at least 5 issues, the most duplicated) |
| P2 | `merge_artifacts` on divergent values (foreach outputs, `@catch` var, `_catch_exception`); unpickling needs libs in the join step | Collect divergent values first (`[i.x for i in inputs]`), then `merge_artifacts(inputs, exclude=[...])` | #1175, #1399, #599, #253, #394, #555 |
| P3 | Nested foreach without a join per level; a step that is both a join and a split/switch; crossing branches | One join per split, nested in order; put a plain step between a join and the next split | #1175, #2597, #182 |
| P4 | `self.next` inside `if/else` | `self.next({k: self.a, ...}, condition="attr")`. No `@catch` on switch steps, and a switch can't also be a join | #71 (15 comments), #1647, PR #2556, #2597; Argo-only bugs #2713, #3043, #3230, #3334 |
| P5 | Unpicklable artifacts (Keras/TF, lambdas, clients, locks) | Store plain data or library-native bytes; keep clients local; `ConfigValue.to_dict()` before storing | #129, #391, #553, #106, #2469 |
| P6 | Top-level import of a package only in @pypi or the image; @pypi envs are clean (drop image packages); `python="3.11"` means 3.11.0; Mac→Linux solve errors | Import inside steps; pin the full Python version; `CONDA_OVERRIDE_GLIBC=2.17` for cross-platform solves | #1296, #1904, #1930 (13 comments), #3355 (open), #2725, #302 |
| P7 | Instantiating a FlowSpec from tests/other modules causes `OSError: could not get source code` | Use the Runner API plus Client asserts; unit-test logic as plain functions; monkeypatching doesn't reach the subprocess | #133, #842, #1810, #140, #424, #91, #117 |
| P8 | Runner gotchas: inherits env vars (nested flows pick up `--environment`), mutator params (fixed by default in 2.19.7), param name mapping (#1886), pydantic import in the driver (#2462 open) | Pass params by CLI name; keep the driver script lean | #2538, #2546, #2717, #1885, #2462 |
| P9 | Parameter default depending on another Parameter; enum choices; assigning to a Parameter/class attr ("Flow level attributes and Parameters are not modifiable"); reserved names | Derive values in `start`; validate manually; use Config for structured config | #139, #2117, #422, #418, #1753 |
| P10 | YAML Config without a parser; non-object `--config-value`; `config_expr` confusion; storing a `ConfigValue` | `parser=` for YAML; `config_expr("name.x")` for flow-level decorators; `.to_dict()` | #2977, #3390, #2725, #2469, #2717 |
| P11 | Foreach over a `set` (duplicates/skips); assuming `inputs` order; empty foreach list; `@catch` on the foreach *split* step is rejected ("@catch is not supported in foreach split steps") | Always use a list; key results by a stored value; put `@catch` on the per-item step | #469 (open), #3004 (open), #301, #2982 |
| P12 | Expecting failure callbacks; partial artifacts on crash; no flow-level timeout; `@timeout` is Unix-only | `@catch(var=)` + `@retry`, then check downstream; `@exit_hook` (2.16+) for notifications | #1447, #751, #1113, #416, #2981 |
| P13 | Plain Python wrapper decorators in the wrong order cause `'NoneType' object is not callable` | `user_step_decorator` / `StepMutator` / `FlowMutator`; custom decos go above `@step` | #751, #2678, #3025, #2739, #564, #1423 |
| P14 | `@kubernetes`/`@batch` in code expecting local runs | `@resources` in code, `--with kubernetes` at run time | #2588, #1423 (9 comments), #564 |
| P15 | Non-`.py` files missing remotely | `--package-suffixes`, `IncludeFile`, or `Config` | #670, #124 (10 comments), #2512 |
| P16 | Resume: `S3(run=self)` data not copied; plain `resume` picks the wrong origin | Pass `--origin-run-id` explicitly; read via `current.origin_run_id` | #664, #2848, #1851, #1958 |
| P17 | `namespace(None)` at module level doesn't apply in steps (2.19.x regression, fix PR #3063 open) | Call it inside the step or use `--namespace` | #2734, #1018, #3341 |
| P18 | Sequential loops via foreach hacks | Recursion (2.18+ docs) | #1266, #71 |
| P19 | Cards: duplicate stacked `id`, NaN or duplicate columns in Table | Unique `id` per stacked card; clean DataFrames | #3347, #3437, #1023, #2794, #2466 |

## Frequently requested use cases

Run from Python/notebook/another flow (Runner, NBRunner); test with pytest; pass data
between flows (Client, `@trigger_on_finish`); conditionals/early exit on empty data;
dynamic fan-out; sequential loops; GPU steps (`@resources(gpu=)` + `--with`, @conda
replaces the CUDA env, #250 14 comments); local dev while keeping remote settings;
per-step failure alerts; YAML config variants; Linux-only packages from a Mac; saving
ML models; resume and memoization; debugging a step (#89, 17 comments, open); per-step
container image (#489, 37 comments, light-ref).

## Items to verify in code (open questions)

- Is the YAML Config parser built in? (#2977)
- Status of #2734 (namespace) and #3355 (Python pin) at 2.19.41.
- Exact `@retry` maximum `times` (docs say 4).
- `@catch` on switch steps and on foreach split steps: check the guard messages in code.
- Does `merge_artifacts` handle the `_catch_exception` conflict?
