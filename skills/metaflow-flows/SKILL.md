---
name: metaflow-flows
description: Write, run, test, and debug Metaflow workflows (Python `FlowSpec` classes with `@step` methods). Use when the user mentions Metaflow, FlowSpec, `@step`, `self.next`, or a Metaflow flow/pipeline. Also use when they want to turn a Python/ML script into a Metaflow flow, fan out with foreach, branch and join, add conditional or looping steps, use Parameters, Config, or IncludeFile, use @retry/@catch/@timeout/@resources/@pypi/@conda/@card, inspect runs with the Client API (`Flow`, `Run`, `namespace`), test flows with the Runner API or pytest, or resume a failed run. Covers Metaflow 2.19. Not for Airflow, Prefect, Dagster, Kubeflow Pipelines, or other orchestrators unless converting them to Metaflow.
---

# Writing Metaflow flows

Metaflow models a workflow as a Python class. Each `@step` method is a step. Any value
assigned to `self.<name>` becomes a persisted **artifact**, and each step calls
`self.next(...)` to choose what runs next. A flow runs locally with
`python flow.py run`. The same file can later run on cloud compute or be deployed to a
scheduler without changes.

## Minimal flow

```python
from metaflow import FlowSpec, Parameter, step


class HelloFlow(FlowSpec):
    n = Parameter("n", default=3, help="How many numbers")

    @step
    def start(self):
        self.numbers = list(range(self.n))   # artifact: persisted, visible to later steps
        self.next(self.compute)              # always the LAST statement

    @step
    def compute(self):
        self.total = sum(self.numbers)
        self.next(self.end)

    @step
    def end(self):                           # no self.next() in end
        print("total", self.total)


if __name__ == "__main__":
    HelloFlow()
```

```bash
python hello.py check            # validate the graph without running
python hello.py run --n 5        # run locally (stores results in ./.metaflow)
python hello.py show             # print the steps and transitions
python hello.py resume           # re-run from the failed step of the last run
```

## Hard rules (the most common mistakes)

1. **`self.next(...)` is the last statement** of every step except `end`. The graph is
   parsed statically, so never call it inside `if`/`else`, `try` or a loop. To choose a path,
   use a switch: `self.next({"a": self.a, "b": self.b}, condition="attr_name")`.
2. **A join step starts with an empty `self`.** Artifacts from before the split are *not*
   carried over automatically. Reassign what you need from `inputs`, then call
   `self.merge_artifacts(inputs, exclude=[...])` for the rest. Collect per-branch values
   yourself first (`[i.x for i in inputs]`), because values that differ between inputs make
   `merge_artifacts` raise.
3. **Every split needs exactly one join**, nested in order. This applies to static splits
   (`self.next(self.a, self.b)`) and to foreach. A nested foreach needs one join per level.
   Switch paths do **not** join; they converge on a normal step. A step can't be both a join
   and a split.
4. **`foreach=` takes the attribute name as a string**, and that attribute must be a
   non-empty **list**: `self.items = [...]; self.next(self.work, foreach="items")`. Read
   the item with `self.input`. Store it (`self.item = self.input`) so the join can tell
   results apart. Don't rely on the order of `inputs`.
5. **Artifacts must be picklable data.** Keep clients, connections, open files and lambdas
   as local variables. Parameters, Configs and class attributes are **read-only**, so
   derive new artifacts instead (`self.scaled = self.lr * 2`).
6. **Decorators go above `@step`.** Use the order `@catch` > `@retry` > `@step`. Never put
   `@catch` on the step that starts a foreach, or on a switch step. Put it on the per-item
   step and check `if inp.<var>:` in the join.
7. **Import heavy or optional libraries inside the step that uses them.** With
   `@pypi`/`@conda`, each step sees only its declared packages, and you must run with
   `python flow.py --environment=pypi run` (the option goes **before** `run`).
8. **Size steps with `@resources(cpu=, memory=, gpu=)`.** It's portable and ignored locally.
   Don't hard-code `@kubernetes`/`@batch` unless the user has a cloud stack and wants that
   step to always run remotely.
9. **Settings from a file go in a `Config`, parsed by Metaflow's built-in parsers.** Load a
   YAML/JSON/TOML file with `Config(...)`, never with a `Parameter` that holds a path or
   with `open()`, because only a `Config` can drive decorators. **Never write your own YAML
   parser:** `from metaflow import yaml_parser` works even when PyYAML isn't installed. See
   "Settings from a config file" below. Use Parameters for per-run values.
10. **Test with the Runner API, never by instantiating the flow class.** `Runner` doesn't
    raise when a step fails, so assert on `running.status == "successful"` and then on
    `running.run.data`.

Step names must be lowercase `[a-z0-9_]`. `name`, `next`, `input`, `index` and `cmd` are
reserved. Parameter names like `tags`, `namespace`, `with` and `run-id` are reserved too.

## Choosing the graph shape

| The user wants | Use | Reference / example |
| --- | --- | --- |
| Sequential stages | linear `self.next(self.b)` | `examples/linear_flow.py` |
| Different computations side by side | `self.next(self.a, self.b)` + join | `examples/branch_join.py` |
| The same work over many items (files, dates, hyperparameters) | `foreach="items"` + join | `examples/foreach_aggregate.py` |
| A grid (A × B) | nested foreach, one join per level | `examples/nested_foreach.py` |
| Skip or choose a path at run time | switch `self.next({...}, condition="x")` | `examples/conditional_switch.py` |
| Repeat until converged or a limit is reached | recursion: a switch that points back at the same step | `examples/recursion_loop.py` |

Full rules, combinations and linter error fixes: `references/dag-patterns.md`.

## Settings from a config file

When settings come from a YAML (or JSON/TOML) file, use this pattern. It works from any
working directory and needs no extra packages:

<!-- verify-same-as: examples/config_file_flow.py -->
```python
import os
from metaflow import Config, FlowSpec, config_expr, project, retry, step, timeout, yaml_parser

HERE = os.path.dirname(os.path.abspath(__file__))   # relative paths resolve against the cwd


@project(name=config_expr("cfg.project"))     # flow-level decorator: config_expr("...")
class ConfigFileFlow(FlowSpec):
    # yaml_parser is built into Metaflow (vendored YAML). Do NOT hand-write a parser.
    cfg = Config("cfg", default=os.path.join(HERE, "config.yaml"), parser=yaml_parser)

    @retry(times=cfg.train.retries)            # step decorator: the class attribute, no self
    @timeout(minutes=cfg.train.timeout_minutes)
    @step
    def start(self):
        self.model_name = self.cfg.model.name  # in steps: self.cfg.<key>
        self.next(self.end)

    @step
    def end(self):
        pass


if __name__ == "__main__":
    ConfigFileFlow()
```

- **Rename to match the request:** `cfg`, `ConfigFileFlow` and `config.yaml` are
  placeholders. If the user names the config or its option (for example "call it
  `settings`"), use that name in `Config("settings", ...)`, the class attribute and every
  `config_expr("settings....")`. The config name is what users type after `--config`.
- **Switching files:** use `python config_file_flow.py --config cfg other.yaml run`. The
  syntax is `--config <config name> <file>`, and it goes **before** `run`. A Config does
  **not** create a `--<name>` option (no `--cfg`). Write this exact command in docstrings and messages.
- **Inline values:** `--config-value cfg '<JSON>'` replaces the **whole** config, not
  individual keys, so pass every key the flow reads.
- **Don't** use `Parameter("cfg")` plus `open()`, read `sys.argv` yourself, or load the
  file at import time. Decorators can't see Parameters, so those approaches can't configure
  `@retry`, `@timeout` or `@project`.
- **Other formats:** JSON is the default (no `parser=`). For TOML, use
  `parser="tomllib.loads"`. Also built in: `requirements_txt_parser`, `pyproject_toml_parser`.
- Verified examples: `examples/config_file_flow.py` (this flow) and
  `examples/params_config_flow.py` (Config combined with Parameters). More detail:
  `references/parameters-and-configs.md`.

## Workflow when writing a flow

1. Sketch the steps and their shape (table above). Keep each step a meaningful unit of work
   (a resumable checkpoint), not one line of code and not hours of work.
2. Write the flow. Put the inputs as `Parameter`s/`Config`, compute in steps, and leave
   useful results on `self` in `end`, because `Run.data` only exposes the end step.
3. Run `python flow.py check`, then `python flow.py run` with small inputs. Fix and
   `resume` on failure.
4. Verify the results with the Client API, or with a Runner-based pytest for anything
   that will be maintained.

## Reading results

```python
from metaflow import Flow, namespace
run = Flow("HelloFlow").latest_successful_run   # latest_run may still be running or failed
print(run.data.total)                            # artifacts of the end step
print(run["compute"].task.data.total)            # any step's artifacts
```

The Client sees only your own runs by default (`namespace(None)` shows all of them). In
local mode it finds runs through the `.metaflow/` directory in the working directory or a
parent directory. See `references/client-and-runner.md`.

## References (read when the task needs them)

| File | Read when |
| --- | --- |
| `references/dag-patterns.md` | branches, foreach, nested foreach, conditionals, recursion, linter errors |
| `references/artifacts-and-data.md` | what can be stored, join semantics, `merge_artifacts`, `current`, `IncludeFile` |
| `references/parameters-and-configs.md` | CLI parameters, config files (JSON/YAML/TOML), config-driven decorators |
| `references/failure-handling.md` | `@retry`, `@catch`, `@timeout`, `@exit_hook`, partial failures |
| `references/dependencies-and-resources.md` | `@pypi`/`@conda`, imports, multi-file projects, `@resources` |
| `references/client-and-runner.md` | inspecting runs, namespaces, Runner/NBRunner, **pytest** |
| `references/debugging-and-resume.md` | logs, `resume`, `spin` |
| `references/cards.md` | HTML reports, charts, live progress |
| `references/composition.md` | custom step decorators, flow mutators, shared base flows |
| `references/remote-and-production.md` | Kubernetes/Batch, Argo/Step Functions, `@schedule`, `@trigger`, `@project` (brief) |

Every file in `examples/` is a complete flow that is verified to run against Metaflow
2.19. Copy the closest one as a starting point. `examples/test_flows.py` shows pytest
with Runner.

## Version notes

- Conditionals and recursion need Metaflow 2.18+. `Config` needs 2.13+. Custom decorators,
  mutators and `@exit_hook` need 2.16+. `spin` and `@step(start=True)` need 2.19+.
- If the user's project pins an older version, check it with `python -c "import metaflow; print(metaflow.__version__)"` and avoid the newer features.
- Don't use legacy APIs: `@conda(libraries=...)` (use `packages=`), `self.script_name`,
  `current.tags`, `run.steps()` / `step.tasks()` (iterate instead).
