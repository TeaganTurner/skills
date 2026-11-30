# Client API, Runner API, and testing

## Client API: read results of past runs

```python
from metaflow import Flow, Run, Step, Task, namespace

run = Flow("TrainFlow").latest_successful_run   # latest_run may be running or failed
print(run.id, run.successful, run.finished, run.created_at)
model = run.data.model                          # Run.data = artifacts of the END step

run = Run("TrainFlow/1712345678")               # pathspecs are strings: "Flow/run_id"
task = run["train"].task                        # one task of a step
value = task.data.score                         # loads artifacts lazily
value = task["score"].data                      # loads only this one artifact
for task in run["process"]:                     # iterate a step = all its tasks (foreach)
    print(task.index, task.data.result)
print(task.stdout, task.stderr, task.exception, task.successful)

for r in Flow("TrainFlow").runs("prod"):        # newest first, optionally filtered by tags
    ...
```

- `Run.data` only covers the end step's artifacts. Artifacts from other steps are reached
  through `run["step"].task.data`. Anything that should be easy to read later belongs in `end`
  (via `merge_artifacts` or reassignment).
- `Step.task` returns *one* task. For foreach steps, iterate over the step instead.
- Iterating a `Run` yields its `Step`s. `run.steps()` / `step.tasks()` are legacy.
- Tags: `python flow.py run --tag exp1`, then `Flow("F").runs("exp1")`. Change tags with
  `run.add_tags([...])` / `run.remove_tags([...])`.

### Namespaces

The Client only sees runs in the current namespace, which defaults to `user:<your username>`.
Runs by other users and production deployments are hidden and raise
`MetaflowNamespaceMismatch` ("Object not in namespace").

- To see everything, call `namespace(None)`. Call it **inside the step or function** that
  uses the Client, not only at module import time.
- To see a production deployment, use `namespace("production:<token>")`. To select a
  user, use `namespace("user:alice")`.
- Inside a running flow, prefer `python flow.py run --namespace=...` over hard-coding a
  namespace.

### Where runs are found (local mode)

With the default local metadata, runs are stored in a `.metaflow/` directory in the working
directory where the flow was launched. The Client searches for `.metaflow` starting from its
own working directory and moving up through the parent directories. If a notebook or script
in another directory finds no runs, do one of these:

- run it from the flow's directory (or a child directory)
- set `METAFLOW_DATASTORE_SYSROOT_LOCAL=/path/to/flow_dir`
- call `metadata("local@/path/to/flow_dir")`

With a metadata service (Outerbounds or a deployed Metaflow), this doesn't apply.

### Reading data from another flow

```python
from metaflow import Flow, FlowSpec, namespace, step

class ScoreFlow(FlowSpec):
    @step
    def start(self):
        namespace(None)    # or a specific namespace
        self.model_run = Flow("TrainFlow").latest_successful_run.pathspec
        self.model = Flow("TrainFlow").latest_successful_run.data.model
        self.next(self.end)
    ...
```

To *trigger* a flow when another one finishes, see `@trigger_on_finish` in
`remote-and-production.md`.

## Runner API: run flows from Python

```python
from metaflow import Runner

with Runner("train.py", show_output=False).run(lr=0.1, epochs=3) as running:
    if running.status != "successful":          # "successful" | "failed" | "timeout" | "running"
        raise RuntimeError(running.stderr)
    run = running.run                          # a Client Run
    print(run.data.model)
```

- Pass flow Parameters as keyword arguments, using the CLI name with dashes turned into
  underscores. Values are type-checked, and unknown names raise an error.
- `run()` also accepts run options: `tags=["exp"]`, `max_workers=4`, `max_num_splits=500`.
- **Top-level options** go in the `Runner(...)` constructor:
  - `environment="pypi"`
  - `decospecs=["retry", "kubernetes"]`, the equivalent of `--with`
  - `config_value=[("cfg", {"lr": 0.1})]` / `config=[("cfg", "prod.yaml")]`
  - `pylint=False`
  - `cwd=` to set the working directory, and with it where `.metaflow/` goes
  - `env={...}`
- **A failed run doesn't raise.** Always check `running.status` or `running.run.successful`.
  A `RuntimeError` is raised only when the flow can't start at all (syntax or lint error,
  bad parameter).
- Use it as a context manager, or call `runner.cleanup()` yourself.
- `Runner(...).resume(origin_run_id="123", step_to_rerun="train")` resumes a run.
  `Runner(...).spin("123/train", persist=True)` runs a single step (see
  `debugging-and-resume.md`).
- Async variants are `await Runner(...).async_run(...)`, then `await running.wait()` /
  `async for _, line in running.stream_log("stdout")`.
- The file passed to Runner must define **exactly one** FlowSpec subclass. Put shared base
  classes in a separate module.

### Notebooks: NBRunner

```python
# One cell: imports + the whole flow class + this as the LAST line. No __main__ block.
from metaflow import FlowSpec, NBRunner, step

class NBFlow(FlowSpec):
    @step
    def start(self):
        self.x = 1
        self.next(self.end)

    @step
    def end(self):
        pass

run = NBRunner(NBFlow, base_dir=".").nbrun()   # returns a Client Run
```

`base_dir` controls where the temp flow file and `.metaflow/` are written. Set it if the flow
reads relative paths.

## Testing flows with pytest

**Never instantiate the flow class** (`MyFlow()`) in a test or import it to call steps.
That raises errors like `OSError: could not get source code`. Do this instead:

1. Put business logic in plain functions (or a module next to the flow) and unit-test those
   directly.
2. Integration-test the flow with `Runner`, then assert through the Client.

```python
import os
import pytest
from metaflow import Runner

HERE = os.path.dirname(os.path.abspath(__file__))

@pytest.fixture(scope="module")
def run():
    with Runner(os.path.join(HERE, "my_flow.py"), cwd=HERE, show_output=False).run(n=3) as r:
        assert r.status == "successful", r.stderr
        return r.run

def test_result(run):
    assert run.data.total == 6
    assert sorted(t.data.length for t in run["measure"]) == [5, 6, 6]
```

- `scope="module"` / `"session"` runs the flow once for many assertions.
- To keep the repo clean, write runs to a temp dir with `cwd=str(tmp_path)` (the flow file
  can live anywhere).
- Monkeypatching doesn't reach inside the flow, because it runs in subprocesses. Use
  Parameters, Configs or environment variables (`Runner(..., env={...})`) to inject test
  settings.
- Use small Parameter values (few items, few epochs) for tests.

See `examples/test_flows.py`. It also covers asserting on an expected failure.
