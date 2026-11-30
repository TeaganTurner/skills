# Artifacts and data flow

## Artifacts

Anything you assign to `self.<name>` inside a step is pickled and stored as a versioned
**artifact** when the step finishes. Later steps read it as `self.<name>`, and so does the
Client API after the run (`Run("Flow/123").data.<name>`).

- Store data, not handles. Pickle can't store DB connections, HTTP clients, file handles,
  locks, generators or lambdas. Keep these as local variables in the step and recreate
  them where needed.
- Models: prefer the library's own serialization, stored as `bytes` or a path.
  For example, `self.model_bytes = buf.getvalue()` after `joblib.dump`, or `model.save_pretrained`
  to a dir and then the bytes. Plain sklearn objects pickle fine.
- An artifact that holds an object from a third-party package (e.g. a pandas DataFrame) needs
  that package importable in every step that reads it. This matters with `@pypi`/`@conda`.
- Large data (multi-GB): store references (paths/URIs) and use `metaflow.S3` or your
  storage client. Artifacts work best up to roughly hundreds of MB.
- Names starting with `__` aren't persisted. Names starting with `_` are persisted but
  hidden from the Client.
- Read-only names include `self.input`, `self.index`, `self.name` and any Parameter,
  Config or class-level constant. Assigning to one fails at run time with "Flow level
  attributes and Parameters are not modifiable".
- You can't assign `self` or an element of `inputs` to an attribute.

## Data through branches and joins

- **Linear steps and a single switch path:** every artifact from earlier steps is visible.
- **Inside a split** (static or foreach): every branch sees all artifacts that existed
  before the split.
- **Join step:** `self` starts **empty**. Nothing from before the split, and nothing from
  the branches, is on `self` until you put it there. (Parameters and Configs are always
  available.) Reading `self.x` in a join without assigning it raises
  `AttributeError: Flow X has no attribute 'x'`.

In the join you can:

```python
@step
def join(self, inputs):
    self.a_result = inputs.a.result                 # one branch, by step name (static split)
    self.all_results = [i.result for i in inputs]   # all branches / foreach tasks
    self.merge_artifacts(inputs, exclude=["result"])  # carry over everything else
    self.next(self.end)
```

### `merge_artifacts(inputs, exclude=None, include=None)`

- Copies onto `self` every artifact that has **the same value** on all inputs, plus every
  artifact that exists on only one input.
- If an artifact has **different values** across inputs, the call raises
  `UnhandledInMergeArtifactsException` and nothing is merged. To fix it, either set that
  name on `self` **before** calling (already-set names are skipped) or list it in
  `exclude`.
- Per-item foreach results always differ, so collect them yourself first and then exclude
  them.
- With `@catch(var="err")`, `err` differs between inputs, so exclude it (or handle it first).
- `include=[...]` merges only the listed names. It raises `MissingInMergeArtifactsException`
  if a name is missing. `include` and `exclude` can't be used together.
- It can only be called in a join step. Merging unpickles values, so the join needs the
  same libraries as the branches.

## Foreach specifics

- `self.input`: this task's item. `self.index`: its position. Both are `None` outside a foreach.
- `self.foreach_stack()`: a list of `(index, num_splits, value)`, one entry per nesting level.
- In the join, don't rely on the order of `inputs`. Key results by a value you stored
  (`{i.item: i.result for i in inputs}`).

## `current`: runtime context

```python
from metaflow import current

current.flow_name, current.run_id, current.step_name, current.task_id
current.pathspec        # "Flow/run_id/step/task_id"
current.retry_count     # 0 on the first attempt
current.origin_run_id   # set when this run is a `resume`, else None
current.namespace, current.username
current.is_running_flow
current.tempdir
current.card            # only with @card
current.project_name, current.branch_name, current.is_production  # only with @project
current.trigger         # only with @trigger / @trigger_on_finish
```

`current` only works while a flow is running. Use `current.task_id` or `current.pathspec`
to build unique external keys (S3 paths, table names) so that parallel tasks don't
overwrite each other. Don't use the legacy `self.script_name` or `current.tags`.

## Including local files

To read a small local file, either use `IncludeFile` (versioned, travels with the run) or a
Config (for settings).

```python
from metaflow import FlowSpec, IncludeFile, step

class F(FlowSpec):
    data = IncludeFile("data", default="data.csv", is_text=True, help="Input CSV")
    # self.data holds the file CONTENTS (str, or bytes with is_text=False)
```

Override with `python f.py run --data other.csv`. A relative path resolves against the
working directory. Reading arbitrary files with `open()` inside steps works locally but
breaks on remote compute unless the files are packaged (`--package-suffixes`).

## Inspecting artifacts from the CLI

```bash
python flow.py dump <run_id>/<step>          # artifacts of all tasks in a step
python flow.py logs <run_id>/<step>[/<task>] # stdout/stderr
```
