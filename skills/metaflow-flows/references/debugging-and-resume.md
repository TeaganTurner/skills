# Debugging, resume, and spin

## Validate before running

```bash
python flow.py check     # validate the graph (no execution)
python flow.py show      # print the steps and transitions
```

If pylint is installed, `run` also lints the flow. Pass `--no-pylint` to skip that, for
example when imports exist only inside `@pypi` environments.

## Find what failed

```bash
python flow.py logs <run_id>/<step>             # stdout + stderr of all tasks in the step
python flow.py logs <run_id>/<step>/<task_id>
python flow.py dump <run_id>/<step>             # artifacts
```

```python
from metaflow import Flow
run = Flow("MyFlow").latest_run
for step in run:
    for task in step:
        if not task.successful:
            print(task.pathspec, task.exception)
            print(task.stderr)
```

To use a debugger or breakpoints, run with `--max-workers 1` so tasks run one at a time.

## Resume: fix and continue a failed run

```bash
python flow.py resume                              # resume the latest local run
python flow.py resume --origin-run-id 1712345678   # resume a specific run (preferred)
python flow.py resume train                        # re-run from step `train`, even if it succeeded
```

- Resume creates a **new run**. Steps that succeeded before the failure point are cloned
  rather than re-executed, so their artifacts are reused **even if you changed their code**.
  Execution restarts at the failed step, or at the step you name.
- You can't skip over a failure. If you name a step after the failed one, execution still
  restarts at the failed step.
- Parameter values and Configs from the original run are reused and can't be changed.
- Inside the resumed run, `current.origin_run_id` holds the original run id.
- Data written outside artifacts (e.g. to S3 under a path containing `current.run_id`) is
  not copied. Read it using `current.origin_run_id` if needed.
- Recursion resumes from the last completed iteration.
- From Python: `Runner("flow.py").resume(origin_run_id="1712345678")`.

Prefer `--origin-run-id` with an explicit id, because "the latest run" may not be the one
you expect.

## Spin: run a single step in isolation (Metaflow 2.19+)

`spin` executes one step using the input artifacts of a previous run, without running the
rest of the flow. Use it for fast iteration on one step.

```bash
python flow.py spin train                        # inputs from the latest run's `train` step
python flow.py spin 1712345678/train             # inputs from a specific run
python flow.py spin train --persist              # keep the output artifacts
python flow.py spin train --artifacts-module overrides.py   # overrides.py defines ARTIFACTS = {...}
```

```python
from metaflow import Runner
with Runner("flow.py").spin("train", persist=True) as spin:
    assert spin.task["model_score"].data > 0.8
```

- By default, outputs aren't persisted and aren't visible to the normal Client.
  With `--persist`, they go to `./.metaflow_spin`; read them via `inspect_spin(".")`.
- Spin runs locally only, not on remote compute. `@pypi`/`@conda` are supported.
- It may not work on all flows that use conditionals. Fall back to `resume <step>` in that
  case.
- Flow Parameters can't be passed to spin. It reuses the original run's values.
