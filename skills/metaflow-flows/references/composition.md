# Composition: custom decorators, mutators, base flows (Metaflow 2.16+)

Use these when the same cross-cutting behavior (timing, logging, standard retries,
shared parameters) repeats across steps or flows. For a single flow, plain code is usually
simpler. Verified example: `examples/custom_decorators.py`.

## Custom step decorator: `@user_step_decorator`

```python
from metaflow import user_step_decorator

@user_step_decorator
def timed(step_name, flow, inputs=None, attributes=None):
    import time
    t0 = time.time()
    yield                                  # the step body runs here
    flow.duration = time.time() - t0       # after-code: only on success; may set artifacts
```

- The function must be a generator with the signature `(step_name, flow, inputs=None,
  attributes=None)`.
  - `flow` is the step's `self`.
  - `inputs` is set only for join steps.
  - `attributes` holds the decorator's keyword arguments, e.g. `@timed(unit="ms")`.
- **Yield exactly once.** Code before the yield runs before the step. Code after it runs
  only if the step succeeds, and it runs before artifacts are saved.
- To handle exceptions, wrap the yield: `try: yield` / `except Exception: ...; raise`.
- To skip the step body, use `yield {}`. If you never yield, the step is skipped too.
  A decorator can't change the step's `self.next` target.
- Apply it above `@step`: `@timed`, or `@timed(unit="ms")`. To apply it to every step
  without editing code, use `python flow.py run --with mymodule.timed`.
- Temporary attributes you don't want persisted: `del flow.tmp` after the yield.
- Decorator modules are packaged with the flow automatically.

A class-based alternative is `UserStepDecorator`, with `pre_step(step_name, flow, inputs)`
and `post_step(step_name, flow, exception)`.

## Flow mutator: change decorators/parameters at startup

```python
from metaflow import FlowMutator

class standard_retries(FlowMutator):
    def init(self, times=2):               # init(), NOT __init__
        self.times = times

    def mutate(self, mutable_flow):
        for name, mstep in mutable_flow.steps:
            mstep.add_decorator("retry", deco_kwargs={"times": self.times},
                                duplicates=mstep.IGNORE)   # IGNORE | OVERRIDE | ERROR

@standard_retries(times=3)                 # above the class
class MyFlow(FlowSpec):
    ...
```

- Mutators run once, when the run starts or the flow is deployed. They can't change
  anything during execution, and they can't add or remove steps.
- Each step exposes:
  - `mstep.decorator_specs`, which yields `(name, module, args, attributes)`
  - `mstep.add_decorator(...)`
  - `mstep.remove_decorator(name)`
- `mutable_flow` gives access to configs (`mutable_flow.cfg`), so behavior can be driven by
  a Config.
- Adding or removing **parameters** (`mutable_flow.add_parameter(...)`) is allowed only in
  `pre_mutate(self, mutable_flow)`, not in `mutate`.
- `StepMutator` (with `mutate(self, mutable_step)`) does the same for a single step and is
  applied above `@step`.

## Base flows (shared Parameters/Configs/mutators)

```python
# team_base.py (a SEPARATE module from the flow file)
from metaflow import Config, FlowSpec, Parameter

class TeamBase(FlowSpec):
    env = Parameter("env", default="dev")
    cfg = Config("cfg", default_value={"bucket": "s3://team-dev"})

    def output_path(self, name):           # helper methods are fine
        return f"{self.cfg.bucket}/{self.env}/{name}"
```

```python
# my_flow.py
from metaflow import step
from team_base import TeamBase

class MyFlow(TeamBase):
    @step
    def start(self):
        self.path = self.output_path("data")
        self.next(self.end)

    @step
    def end(self):
        pass

if __name__ == "__main__":
    MyFlow()
```

- Put base classes in their own module. The Runner API requires the flow file to define
  exactly one FlowSpec subclass.
- Parameters, Configs, mutators and decorators are inherited through normal Python MRO.
- Keep steps in the concrete flow so the graph is easy to read.
