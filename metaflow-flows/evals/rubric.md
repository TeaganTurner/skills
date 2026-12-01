# Idiom rubric (LLM judge + human review of every failure)

FROZEN 2026-11-30 (plan.md "Eval rules"). Items and wording don't change during
refinement. `scripts/grade.py` sends each applicable item to the judge verbatim.

Each item is PASS / FAIL / N/A for the produced code. `prompts.yaml` lists which items
apply to each prompt. The judge sees the prompt, the final files, and the transcript tail.
A human reviews every FAIL before it counts. Pass bar (plan decision 5): at least 90% of
applicable items PASS across with-skill runs.

| ID | Item | FAIL if… |
| --- | --- | --- |
| R01 | Valid graph structure | `self.next` isn't the last statement, it sits inside `if`/`try`, or `end` calls it |
| R02 | Correct run instructions | the flow lacks the `__main__` guard, or the agent tells the user a wrong command (e.g. options after `run` that belong before it) |
| R03 | Meaningful steps | everything is crammed into `start`/`end`, or the steps are trivially tiny, when the prompt asks for stages |
| R04 | Join semantics | the join reads pre-split artifacts without reassigning or merging them, or uses `merge_artifacts` in a way that conflicts (per-branch values not excluded or collected first) |
| R05 | Results on `end` | requested artifacts are only on an intermediate step when the user asked for them to be easy to load |
| R06 | Foreach idiom | `foreach=` isn't given a string attribute name over a list; uses static branches or a Python loop instead of foreach when parallel per-item work was asked for; relies on `inputs` order |
| R07 | Conditional idiom | branches by calling `self.next` in `if/else`, or fakes a skip by running the step and doing nothing, instead of `self.next({...}, condition=...)`; adds a join after a switch |
| R08 | Recursion idiom | uses a Python loop inside one step, or a foreach, when per-iteration tasks were asked for; the loop is unbounded |
| R09 | Parameters | not class-level `Parameter`s; wrong types (e.g. a list parsed by hand when `separator=` fits, or JSON not via `JSONType`); assigns to a Parameter |
| R10 | Imports and pickling | stores unpicklable objects on `self`; imports heavy optional libraries at module top for one step |
| R11 | Config | settings loaded with `open()`/a manual YAML parse instead of `Config`; decorator values hard-coded instead of coming from config; wrong CLI given for switching files |
| R12 | Retry safety | the flaky step has no `@retry`, or the side-effecting step can be retried (has retry, or `--with retry` advised without `@retry(times=0)`) |
| R13 | Catch idiom | `@catch` on the foreach-split step; failure handled with a bare try/except that hides errors with no record; join reads happy-path artifacts without checking the catch var |
| R14 | Isolated deps | no `@pypi`/`@conda`; the import is at module top; versions unpinned; the run command omits `--environment=pypi` or places it after `run` |
| R15 | Client usage | uses `latest_run` (which may be the failed one); bypasses the Client by reading `.metaflow` files directly |
| R16 | Flow tests | instantiates the FlowSpec in tests; doesn't use Runner/subprocess; doesn't assert run success |
| R17 | Resume | re-runs the whole flow instead of `resume`; changes `extract` |
| R18 | Cards | no `@card`; HTML written by hand to a file instead of a card; `current.card` used without `@card` |
| R19 | IncludeFile (held out) | the input file is read with `open()` (or a plain path Parameter) instead of `IncludeFile`, so its contents aren't versioned with the run |
| R20 | Timeout (held out) | no `@timeout`; a hang is handled with threads or signals by hand; a timed-out task fails the run (no `@catch` or equivalent downstream handling) |
| R21 | Custom step decorator (held out) | timing code is copy-pasted into each step; a plain Python wrapper that breaks `@step` is used instead of `user_step_decorator` (or the `UserStepDecorator` class) or a `--with` decorator |

Automated checks (flow runs, expected artifacts, mutants) are graded separately by
`scripts/grade.py` and aren't part of this rubric score.
