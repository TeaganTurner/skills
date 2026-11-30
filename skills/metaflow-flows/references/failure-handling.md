# Failure handling: @retry, @catch, @timeout, @exit_hook

All step decorators go **above** `@step`. Each decorator can appear only once per step.
When stacking them, use this order:

```python
@catch(var="error")                       # outermost: handles the final failure
@timeout(minutes=30)                      # a timeout counts as an exception
@retry(times=3, minutes_between_retries=1)
@step
def call_api(self):
    ...
```

To apply a decorator to every step without editing code, use
`python flow.py run --with retry` (or `--with retry:times=2`).

## @retry

- `@retry(times=3, minutes_between_retries=2)`. The maximum is `times=4`.
- The whole task re-runs from the beginning. Artifacts set during failed attempts are
  discarded, so only the successful attempt's artifacts are visible.
- `current.retry_count` is 0 on the first attempt.
- Use `@retry(times=0)` on steps with external side effects that aren't idempotent
  (payments, emails, writes without upsert). This also stops `--with retry` from retrying them.

## @catch

```python
@catch(var="error", print_exception=True)
@step
def process(self):
    self.result = risky(self.input)
    self.next(self.join)

@step
def join(self, inputs):
    ok = [i.result for i in inputs if not i.error]   # check the var BEFORE reading results
    failed = [i.input_name for i in inputs if i.error]
    self.next(self.end)
```

- If the step raises, the exception is stored in `self.<var>` and the flow continues.
- In that case the step's other artifacts (like `result`) are **missing** downstream.
  Always check the var first.
- Without `var=`, the exception isn't stored anywhere you can check.
- With `@retry`, `@catch` takes over only after all retries fail.
- **Not allowed** on the step that starts a foreach (the one calling `self.next(..., foreach=)`),
  and not on a switch step. Put `@catch` on the per-item step instead.
- In a join, exclude the catch var from `merge_artifacts`, because its value differs between
  inputs.
- Store the item before the risky code (`self.item = self.input` as the first line) so the
  join can report which items failed. An artifact assigned before the exception survives
  when the error comes from your code.

## @timeout

- `@timeout(seconds=..., minutes=..., hours=...)`. The values add up.
- When the time runs out the step fails with an exception, so `@retry` and `@catch` apply to
  it as well.
- There's no flow-level timeout. Locally, steps have no timeout by default. It works on
  Unix only.

## @exit_hook (flow-level, Metaflow 2.16+)

```python
from metaflow import FlowSpec, exit_hook, step

def notify_failure(run):
    # `run` is a Client Run, or None if the run failed during initialization.
    print("FAILED:", run.pathspec if run else "init failure")

def notify_success(run):
    print("OK:", run.pathspec)

@exit_hook(on_error=[notify_failure], on_success=[notify_success])
class MyFlow(FlowSpec):
    ...
```

- Hooks run once after the flow finishes. They can't produce artifacts or use `@pypi`.
- They're supported on local runs and Argo Workflows.

## Patterns

- **Partial failures in a fan-out:** use `@catch` on the per-item step and filter in the join.
  See `examples/retry_catch.py`.
- **Flaky external calls:** `@retry(times=3, minutes_between_retries=1)` together with an
  idempotent write.
- **Stop the whole run on bad input:** raise in `start`. Don't add `@catch` there.
- **Fix and continue after a failure:** `python flow.py resume`. See `debugging-and-resume.md`.
