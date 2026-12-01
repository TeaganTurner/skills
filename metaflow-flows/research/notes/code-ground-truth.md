# Code and tests ground truth (raw research)

Source: research agent pass over `metaflow-flows/sources/metaflow` @ `2551e21` (2.19.41), 2026-11-30, plus
direct checks marked "(verified)". Paths are relative to `metaflow-flows/sources/metaflow/`.
**Code wins over docs.**

## Headline corrections to old training data

- `@step(start=True)` / `@step(end=True)` exist; a single bare `@step` flow is valid
  (`decorators.py:1121-1185`, `test/unit/graph_inference/`).
- A join step starts with an **empty** datastore. Only Parameters and class constants carry
  over (`task.py:836-850`). Everything else must be reassigned or merged.
- `self.next` must be the **literal last statement**. No `if/else`, `try`, or trailing
  `return` (`graph.py:221-240`). Use the switch form for branching.
- Switch keys must be **literals** (str/number) or `self.<config>.<key>`, never variables
  (`graph.py:171-219`). The condition value must equal a key exactly: use `str(bool)` when
  keys are `"True"/"False"` (`test/core/tests/recursive_switch_inside_foreach.py:26`).
  Bool keys `{True: ..., False: ...}` with a bool condition artifact also work locally
  (verified 2026-11-30: recursion `loop` ran 3 times, then `end`). Argo behavior unverified.
- Switch branches converge **without a join** into a normal step. A conditional path must not
  lead directly into a join (lint `check_ambiguous_joins`, `lint.py:505-522`).
- Nested foreach is **allowed** (the lint check is disabled by default, `lint.py:15,492-500`).
- `Runner.run()` does **not raise** on step failure. Check `running.status` /
  `running.run.successful` (`runner/utils.py:218-252`).
- A Runner flow file must contain **exactly one** FlowSpec subclass. Put base classes in a
  separate module (`runner/click_api.py:221-269`).
- An empty foreach list is an error: "Foreach iterator over *v* … produced zero splits."
  (`flowspec.py:1083-1141`).
- `@retry` max `times` = 4: `MAX_ATTEMPTS = 6` (`metaflow_config.py:622`), check
  `times + 2 > MAX_ATTEMPTS` (`plugins/retry_decorator.py:31-36`) (verified).
- The YAML Config parser is **built in**: `from metaflow import yaml_parser` uses vendored yaml
  (`plugins/parsers.py:1-16`, export `plugins/__init__.py:184`) (verified via import). The docs
  saying "needs pyyaml" are out of date for this parser. Also: `requirements_txt_parser`,
  `pyproject_toml_parser`, `conda_environment_yml_parser`.
- Top-level imports verified: `Config, config_expr, Runner, user_step_decorator, FlowMutator,
  StepMutator, inspect_spin, yaml_parser`.

## Lint checks (`lint.py`) = mistakes to avoid

| Check | Rule |
| --- | --- |
| reserved words (50-55) | Step names `name, next, input, index, cmd` aren't allowed |
| basic steps (60-105) | Exactly one start and one end (by name or annotation); no ambiguity between the two |
| start/end degree (110-155) | start has no incoming edges; end has no `self.next` and isn't a join |
| step names (160-167) | `[a-z0-9_]`, no leading `_` |
| num args (172-189) | `self` or `self, inputs` only; a 2-arg step can't also be a split ("both a join step … and a split step") |
| static transitions (194-202) | missing `self.next()` as the last line |
| valid transitions (207-221) | allowed forms: linear, fan-out, `foreach='var'`, `{...}, condition='var'` |
| unknown transitions / orphans (226-289) | target must exist; every step must be reachable |
| acyclicity (244-263) | no loops, except a single step's self-edge through a switch |
| split/join balance (294-386) | every split joined, in nesting order; no joining unrelated splits; switches don't count as splits |
| switch splits (391-424) | at least 2 cases, a condition variable, non-empty |
| empty foreach (429-441) | at least one step between the foreach split and its join |
| parallel checks (446-487) | `num_parallel` needs `@parallel` and then a join |
| ambiguous joins (505-522) | a conditional path can't go straight into a join; add an intermediate step |

Other runtime guards:
- `@catch` isn't allowed on foreach-split steps or on switch steps (`plugins/catch_decorator.py:48-62`).
- Decorators must sit above `@step` (`decorators.py:37-45`).
- A decorator can't be duplicated on a step (`decorators.py:79-112`).
- Foreach defaults to more than 100 splits → error; raise it with `--max-num-splits` (`runtime.py:1367-1373`).

## `self.next` forms (exact, `graph.py:242-300`)

```python
self.next(self.b)                                         # linear (or out of a join)
self.next(self.a, self.b)                                 # static split
self.next(self.inner, foreach="items")                    # foreach, string literal name
self.next(self.inner, num_parallel=4)                     # @parallel gang
self.next({"x": self.a, "y": self.b}, condition="mode")  # switch
self.next({"go": self.loop, "stop": self.done}, condition="status")  # recursion
```

Runtime errors (`flowspec.py:909-1153`):
- multiple `self.next` calls
- unknown kwargs
- condition attribute missing
- value not in cases → `RuntimeError: Switch condition variable 'v' has value 'val' which is not in the available cases`
- foreach target missing, not iterable, or empty

## `merge_artifacts(inputs, exclude=None, include=None)` (`flowspec.py:738-860`)

- Join-only. `include` and `exclude` are mutually exclusive.
- Names already set on `self` are skipped, so assigning them first resolves conflicts.
- Conflicting SHAs → `UnhandledInMergeArtifactsException`, and nothing gets set.
- A missing `include` name → `MissingInMergeArtifactsException`.
- An artifact present on only one branch is propagated (`test/core/tests/merge_artifacts_propagation.py`).
- `inputs.<step>.x` (static), `inputs[i].x`, or iterate.

## Attributes

- `self.index` and `self.input` are read-only properties (None outside a foreach). They persist
  through a switch and through later linear steps inside a foreach.
- `self.foreach_stack()` is a **method** that returns `[(index, num_splits, value), ...]`.
- Foreach join `inputs` keep foreach order (`test/core/tests/basic_foreach.py`).
  GitHub #3004 claims otherwise (open). Advise keying by a stored value anyway.
- Reserved/ephemeral names: `name, index, input, cmd, script_name, foreach_stack`.
  `__x` names are not persisted. `_x` names persist but are hidden from the Client.
- Parameters and class constants are read-only: "Flow level attributes and Parameters are not
  modifiable" (`task.py:194-207`). A ConfigValue is immutable.
- Assigning `self` or an `inputs` element raises "Flows can't be serialized" (`flowspec.py:1178-1186`).

## Parameter / Config / IncludeFile

- `Parameter(name, default=None, type=None, help=None, required=None, show_default=None, **kwargs)`.
  - Types: str/int/float/bool/JSONType, inferred from `default`.
  - `separator=","` (str only) gives a list.
  - A callable default is deploy-time and receives `ParameterContext(flow_name, user_name, parameter_name, logger, ds_type, configs)`.
  - Reserved names: `params, with, tag, namespace, obj, tags, decospecs, run-id-file, max-num-splits, max-workers, max-log-size, user-namespace, run-id, task-id, runner-attribute-file` (`parameters.py:396-423`).
  - Override with the env var `METAFLOW_RUN_<NAME>`.
- `Config(name, default=None, default_value=None, help=None, required=None, parser=None, plain=False)`.
  - `default` is a path; `default_value` is a str, dict, or callable (not both).
  - JSON mapping by default; set `plain=True` for non-mappings.
  - `parser` is a callable or a dotted string.
  - Access: class-level `cfg.key` (delayed) in step decorators; `config_expr("cfg.key")` for flow decorators and expressions; `**cfg` unpacking; in steps `self.cfg.key` or `self.cfg["key"]`.
  - Resolved before mutators, decorators, and the graph. Parameters are resolved later, so `Parameter(default=cfg.x)` works. Configs can't change on resume.
  - CLI: `--config NAME PATH`, `--config-value NAME JSON` before `run`. Env: `METAFLOW_FLOW_CONFIG(_VALUE)`. Runner: `config_value=[("cfg", {...})]`.
- `IncludeFile(name, required=None, is_text=None, encoding=None, help=None, parser=None, default=...)`.
  - The file is uploaded at "deploy". `is_text=False` gives bytes. A missing non-required file gives None.

## Supported graph shapes (`test/core/graphs/*.json`)

linear, branch, nested_branches, foreach, small_foreach, nested_foreach (3 levels, chained
joins), parallel, switch_basic, switch_nested, switch_in_branch (a switch inside a static split,
whose cases converge in the split's join), switch_in_foreach, branch_in_switch, foreach_in_switch,
recursive_switch, recursive_switch_inside_foreach.

## Instructive behavior from tests

- **Retries:** `@retry(times=N, minutes_between_retries=0)`. `current.retry_count` gives the attempt. Artifacts from failed attempts aren't visible.
- **Catch:** `@catch(var="ex")` stores `task.data.ex` (`.exception`, `.type`). After retries are exhausted, catch adds a fallback attempt (type `FailureHandledByCatch`).
- **Recursion:** artifacts accumulate across iterations (`self.count += 1`), one task per iteration. Resume clones the iterations that completed before the failure.
- **Resume:** sets `current.origin_run_id`. Cloned tasks get `origin-task-id` metadata.
- **Tags:** `--tag` applies to runs, steps, tasks, and artifacts. Filter with `flow.runs(*tags)`. Use `add_tags`/`remove_tags`/`replace_tags`; the list form of `add_tag` is deprecated.

## Composition

- **Inheritance:**
  - Base classes (Parameters, Configs, mutators, even steps) live in a **separate module**.
  - MRO is respected.
  - A base `start` may call a step defined in the subclass.
  - The docs' BaseFlow advice ("not steps") is stricter than the code; recommend no steps in bases anyway for clarity.
- **`@user_step_decorator`:**
  - Signature: a generator `(step_name, flow, inputs=None, attributes=None)`.
  - Yield at most once. Not yielding, or yielding `{}`, skips the step. Yielding a dict passes it to `self.next`.
  - Can wrap the yield in `try`.
  - Goes above `@step`. Apply via `--with module.deco`.
- **`UserStepDecorator` class:** `pre_step` / `post_step(step_name, flow, exception)`. Keyword args only.
- **`StepMutator.mutate(mutable_step)` and `FlowMutator`:**
  - Use `init(self, ...)`, not `__init__`.
  - `pre_mutate` can add or remove parameters; `mutate` can add decorators but not parameters.
  - `step.add_decorator("retry", deco_kwargs={...}, duplicates=step.IGNORE|OVERRIDE|ERROR)`; a string form also works.
  - Applied at deploy time; can't add steps.

## Runner / NBRunner / Deployer

- `Runner(flow_file, show_output=True, profile=None, env=None, cwd=None, file_read_timeout=3600, **top_level_opts)`. Top-level options include `pylint=False`, `environment="pypi"`, `decospecs=[...]`, `config_value=[...]`.
  - `.run(**params_and_run_opts)` and `.resume(origin_run_id=, step_to_rerun=)` return an `ExecutingRun` with `.run`, `.status`, `.returncode`, `.stdout`, `.stderr`.
  - `.spin(pathspec, persist=, artifacts_module=, skip_decorators=)` returns an `ExecutingTask` with `.task`.
  - Async: `async_run`, `wait()`, `stream_log()`.
  - Unknown or mistyped kwargs raise.
- **Canonical pytest pattern:**
  ```python
  @pytest.fixture(scope="session")
  def run():
      with Runner(FLOW, cwd=DIR).run(alpha=0.05) as r:
          return r.run
  def test_ok(run):
      assert run.successful
      assert run.data.result == 145
  ```
- **NBRunner:** `NBRunner(FlowClass, base_dir=...).nbrun(**params)` returns a `Run`; `nbresume` is the resume equivalent.
- **Deployer:** `Deployer(f).argo_workflows().create()` returns a `DeployedFlow`; then `.trigger()` returns a `TriggeredRun`; call `.wait_for_run()` before using `.run`.

## Client

- `Flow`, `Run`, `Step`, `Task` take pathspec strings; keys are strings.
- `Flow.latest_run` may be running or failed. `latest_successful_run` is the newest successful run. Use `runs(*tags)`.
- `Run.data` is the end task's data (None if end hasn't run). Also `.successful`, `.finished`, and indexing with `run["step"]`.
- `Step.task` returns any one task; iterate the step for all tasks.
- `Task.data.x`, `task["x"].data`, `.exception`, `.stdout`, `.index`.
- **Namespace:** defaults to `user:<USER>` (`METAFLOW_USER` overrides). A mismatch raises `MetaflowNamespaceMismatch`. Use `namespace(None)` for global access. The module-level `namespace(None)` regression is GitHub #2734.
- **Local metadata:** the client searches for `.metaflow` from the cwd upward. Override with `METAFLOW_DATASTORE_SYSROOT_LOCAL` or `metadata("local@/path")`.

## Deprecated / legacy (don't generate)

- `FlowSpec.script_name`, `__iter__`, `cmd()`; `Run.steps()`, `Step.tasks()` (iterate instead).
- `current.tags`; `add_tag(list)` (use `add_tags`).
- `@conda(libraries=)` / `@conda_base(libraries=)` → `packages=`.
- `metaflow.datatools` → `metaflow.plugins.datatools` (back-compat alias).

## Still to verify in Phase 3 (by running)

- micromamba auto-install for `--environment=pypi`.
- Module-level `namespace(None)` behavior at 2.19.41 (#2734).
- Exact `python=` pin semantics for @pypi (#3355).
