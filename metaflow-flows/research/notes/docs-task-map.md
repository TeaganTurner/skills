# Docs and tutorials → user tasks (raw research)

Source: research agent pass over `metaflow-flows/sources/metaflow-docs/docs` (paths relative to
`metaflow-flows/sources/metaflow-docs/`) and `metaflow-flows/sources/metaflow/metaflow/tutorials` (00-08), 2026-11-30.
Tutorial notebooks (`.ipynb`) weren't opened. Tutorials 06-08 are described from their READMEs.
Not yet cross-checked against the code; see `code-ground-truth.md` (code wins).

## Tasks (deep scope)

| ID | User request | Main docs | Canonical API | Doc-stated pitfalls |
| --- | --- | --- | --- | --- |
| T1 | Minimal sequential flow, run locally | `docs/metaflow/basics.md`, `docs/api/flowspec.md`; tut `00-helloworld` | `class F(FlowSpec)`, `@step`, `self.next(self.x)`, `if __name__ == '__main__': F()`; `run`, `show` | needs `start` and `end`; `self.next` last statement; steps should take under about 1h; in-step state can't be inspected |
| T2 | Pass data between steps | `basics.md#artifacts`, `docs/scaling/data.md`; tut 01, 02 | `self.x = ...` | branches are the exception to "available in all later steps"; prefer artifacts over `metaflow.S3`; artifacts holding @pypi objects need the package in every consuming step |
| T3 | Static branch/join | `basics.md#branch`; tut 01, 03, 04 | `self.next(self.a, self.b)`; `def join(self, inputs)`; `inputs.a.x` | every branch must be joined; the join takes an extra arg; ambiguous values |
| T4 | Foreach fan-out and aggregate | `basics.md#foreach`, `api/flowspec.md`, `scaling/remote-tasks/controlling-parallelism.md`; tut 02, 06 | `self.next(self.p, foreach='items')`; `self.input`, `self.index` | `foreach=` takes the *name* string of a list attribute; foreach tasks are unnamed, so iterate `inputs`; `--max-num-splits` defaults to 100; `--max-workers` defaults to 16 |
| T5 | Nested foreach | `basics.md`, `api/flowspec.md` (`foreach_stack`) | `self.foreach_stack()` returns `[(index, num_splits, value), ...]` | no complete example in the docs; the docstring snippet has a stray `:`; Airflow can't do nested foreach |
| T6 | merge_artifacts | `basics.md#data-flow-through-the-graph`, `api/flowspec.md` | `self.merge_artifacts(inputs, exclude=[], include=[])` | not both include and exclude; resolve conflicts first; join-only; `UnhandledInMergeArtifactsException`, `MissingInMergeArtifactsException` |
| T7 | Conditional/switch | `basics.md#conditionals` | `self.next({"a": self.a, "b": self.b}, condition='choice')` | a key for every possible value (RuntimeError otherwise); no join needed; keys can be str/int/bool or Config values; spin may misbehave; unsupported on SFN/Airflow/Kubeflow (2.18+) |
| T8 | Recursion (loop a step) | `basics.md#recursion` | `self.next({True: self.loop, False: self.end}, condition='again')`; `getattr(self,'x',0)` | only a single step may self-loop; resume picks up from the latest iteration; one task per iteration |
| T9 | CLI Parameters | `basics.md` params sections, `api/flowspec.md` | `Parameter(name, default, type, help, required, show_default)`; `JSONType`; `is_flag=True` | types: str/float/int/bool/JSONType; type inferred from default; `required` ignored when there's a default; class-level only, read-only; JSON default given as a string |
| T10 | Deploy-time param default | `api/flowspec.md#deploy-time-parameters` | `default=fn(context)` (`flow_name`, `user_name`, `parameter_name`) | `type` is required if the function returns a non-str; evaluated once at deploy |
| T11 | IncludeFile | `api/flowspec.md#includefile`, `scaling/data.md`; tut 01, 02 | `IncludeFile(name, default, is_text, encoding, required)` | `is_text=False` gives bytes; read-only; tutorials use a `script_path()` helper |
| T12 | Config files | `configuring-flows/*.md` | `Config("config", default="c.json", parser="tomllib.loads")`; `@timeout(seconds=config.timeout)`; `self.config.x`; `--config name file` / `--config-value` before `run` | persisted at "deploy" (before a local run); read-only; dot access needs identifier keys; string parsers only need to exist on the launcher; YAML needs pyyaml |
| T13 | Config in flow-level decorators | `basic-configuration.md` | `@pypi_base(packages=config_expr("config.packages"))` | must use `config_expr` above the class (`external-events.md` contradicts this) |
| T14 | Config → Parameter default | `basic-configuration.md` | `Parameter("id", default=cfg.id)` | Configs are evaluated before Parameters; only Parameters can change once deployed |
| T15 | Custom parsers (pydantic, OmegaConf, git) | `parsing-configs.md`, `custom-parsers.md`, `config-driven-experimentation.md` | parser returns a dict; `Config(..., default_value="", parser=fn)` | prefer foreach for ordinary sweeps |
| T16 | `current` | `api/current.md`, `scaling/tagging.md` | `current.run_id/.task_id/.pathspec/.retry_count/.origin_run_id/.card/.project_name/.trigger` | only available during execution; decorator-specific attrs need the decorator; `current.parameter_names` isn't in the API docs |
| T17 | @card reports | `visualizing-results/*.md`, `api/cards.md` | `@card(type='blank', id=...)`; `current.card.append(Markdown/Table/Image/VegaChart/Artifact/ProgressBar)`; `card view/server` | cards never crash the flow; multiple cards need `current.card['id']`; timeout 45s; large artifacts truncated |
| T18 | Dynamic cards | `dynamic-cards.md` | `@card(refresh_interval=1)`; `comp.update()`; `current.card.refresh()` | refresh at most every few seconds; only Markdown/VegaChart/ProgressBar update; keep under about 10MB |
| T19 | @retry | `scaling/failures.md`, `api/step-decorators/retry.md` | `@retry(times=3, minutes_between_retries=2)`; `times=0` for side effects | max 4 per docs (verify against code); only the last attempt's artifacts are visible |
| T20 | @catch | same | `@catch(var='failed', print_exception=True)`; check `inp.failed` downstream | exception stored only if `var` is set; happy-path artifacts missing; runs after retries are exhausted |
| T21 | @timeout | same | `@timeout(seconds=, minutes=, hours=)` | values are cumulative; a timeout counts as an exception (retry/catch apply) |
| T22 | @exit_hook | `scaling/failures.md` | `@exit_hook(on_error=[fn], on_success=[fn])` on the class | no artifacts; no @pypi; run may be None; local and Argo only; 2.16+ |
| T23 | @resources | `api/step-decorators/resources.md`, `remote-tasks/requesting-resources.md` | `@resources(cpu=, gpu=, memory=MB, disk=)` | no effect locally; only with @kubernetes/@batch or deploy |
| T24 | @pypi / @conda | `scaling/dependencies/*.md`, `api/...` ; tut 04 | `@pypi(python=, packages={})`, `@pypi_base`, `@conda_base`; `python f.py --environment=pypi run` | `--environment` goes *before* `run`; only declared packages are visible; import inside steps; pin versions; `libraries` is a legacy alias; `--environment=uv` alternative |
| T25 | Multi-file projects | `scaling/dependencies/project-structure.md` | `package list`; `--package-suffixes .sql` | packages all `.py` under the flow dir; sibling dirs need symlinks; use relative paths |
| T26 | Client API | `metaflow/client.md`, `api/client.md`, `scaling/tagging.md`; tut 03, 04 | `Flow('F').latest_successful_run.data.x`; `Run('F/2')`; `namespace(None)` | keys are strings; filtered by namespace; `Step.task` is arbitrary in a foreach; `latest_run` may be unfinished |
| T27 | Runner API (scripts/tests) | `managing-flows/runner.md`, `api/runner.md` | `with Runner('f.py', show_output=False).run(alpha=5) as r: r.run.data.x`; `async_run` | use a context manager or `cleanup()`; `--with` becomes `decospecs`; params are type-checked |
| T28 | NBRunner | `managing-flows/notebook-runs.md` | `NBRunner(MyFlow, base_dir=...).nbrun(alpha=...)` | whole flow in one cell; NBRunner on the last line; no `__main__` block; temp dir by default |
| T29 | resume | `metaflow/debugging.md`, `runner.md` | `resume`, `resume --origin-run-id N`, `resume <step>`; `Runner.resume()` | successful steps are reused even if their code changed; can't skip past the failure; can't change params; config changes ignored |
| T30 | spin | `authoring-flows/*.md` | `python f.py spin train [--persist] [--artifacts-module m.py]`; `inspect_spin`; `Runner(...).spin(...)` | no metadata or persistence by default; no remote; inputs from the latest run in the namespace; conditionals are flaky; `./.metaflow_spin` |
| T31 | Custom step decorators | `composing-flows/custom-decorators.md`, `advanced-custom-decorators.md` | `@user_step_decorator def d(step_name, flow, inputs=None, attributes=None): ...; yield; ...`; `yield {}` skips the step | `inputs` only for joins; can't change `self.next` target; `del` temp artifacts after yield |
| T32 | Mutators / BaseFlow | `composing-flows/mutators.md`, `baseflow.md` | `class M(FlowMutator): def init(...); def mutate(self, mutable_flow): ... step.add_decorator("retry", deco_kwargs={}, duplicates=step.IGNORE)` | applied at deploy time; can't add/remove steps; use `init` not `__init__`; BaseFlow can't define steps (verify) |

## Light-ref tasks

| ID | User request | Main docs | Canonical |
| --- | --- | --- | --- |
| L1 | Kubernetes / Batch | `scaling/remote-tasks/*.md`; tut 05, 06 | `run --with kubernetes`, `@kubernetes(cpu=, memory=)`; requires a deployed stack |
| L2 | Deploy (Argo / SFN) | `production/scheduling-metaflow-flows/*.md`, `managing-flows/deployer.md`; tut 08 | `argo-workflows create/trigger`; `Deployer('f.py').argo_workflows().create()`; conditionals unsupported on SFN/Airflow/Kubeflow |
| L3 | Cron schedule | `api/flow-decorators/schedule.md` | `@schedule(daily=True | cron=..., timezone=)`; only takes effect when deployed |
| L4 | External event trigger | `production/event-triggering/external-events.md` | `@trigger(event=...)`; `ArgoEvent(name).publish()`; no effect locally |
| L5 | Flow-to-flow trigger | `flow-events.md` | `@trigger_on_finish(flow='A')`; `current.trigger.run.data`; locally `--trigger A/233` |
| L6 | Namespaced deployments | `production/coordinating-larger-metaflow-projects.md` | `@project(name=)`; `--branch`, `--production` |

## Feature versions stated in the docs

`merge_artifacts(include=)` 2.2.1; tag mutation 2.7.1; dynamic cards, VegaChart and the local card viewer 2.11;
Runner/Deployer 2.12; Config 2.13; uv 2.15.8; custom decorators, mutators, BaseFlow and
@exit_hook 2.16; conditionals and recursion 2.18; spin 2.19.

## Doc gaps and bugs to keep out of the skill

- No `docs/api` page for: Config/config_expr, user_step_decorator, FlowMutator/StepMutator,
  @exit_hook, @pypi_base, inspect_spin, Runner.spin, `@card(refresh_interval)`,
  `@pypi(disabled)`, `Parameter(is_flag)`, `current.parameter_names`. Use the code as the reference.
- `external-events.md` uses `@trigger(event=config.x)` without `config_expr`, which contradicts `basic-configuration.md`.
- String parser (`parsing-configs.md`) vs callable parser (`baseflow.md`).
- Typos: `custom-decorators.md` (myprofile vs myprofiler), `custom-parsers.md`
  (git_info vs git_config), `mutators.md` (flow.df vs flow.table), the `foreach_stack` docstring
  (stray `:`), `requesting-resources.md`/`multicore.md` (wrong imports).
- Tutorials 00-08 predate conditionals, Config, spin, custom decorators, cards, Runner and
  exit hooks. Tutorial 04 uses legacy `@conda(libraries=)` and a Python 2.7 branch.
- No complete nested-foreach example in the docs. Recursion-in-foreach (agent
  pattern) is only shown as an image.
- Exclude `docs/v/r/**` (R docs).
