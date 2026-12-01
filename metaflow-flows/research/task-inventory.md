# `metaflow-flows` task inventory

Status: **APPROVED 2026-11-30** (review gate, plan step 4). Approved as-is, with #28 dropped from
the eval set so it has 15 tasks. Per-topic synthesis goes straight into `skills/metaflow-flows/references/`;
the source-organized `notes/` keep the citations.

Target: Metaflow 2.19.41. Evidence lives in `notes/`:
- `docs-task-map.md` (D): docs and tutorials
- `code-ground-truth.md` (C): code and tests, which win on conflicts
- `github-pitfalls.md` (G): real user mistakes, with issue numbers

**Priority**
- **P0**: nearly every user hits it. It must be in SKILL.md itself.
- **P1**: common. It gets a reference file and an example.
- **P2**: less common, or advanced. Reference file only.
- **L**: light-ref (remote and production). Short pointer only.

**Eval?** marks tasks proposed for the about-15-prompt eval set (plan step 10).

## Core authoring (deep)

| # | User request (as phrased to an agent) | Pri | Eval? | Must-know pitfalls | Evidence |
| --- | --- | --- | --- | --- | --- |
| 1 | "Turn this script into a Metaflow flow and run it locally" | P0 | yes | `start`/`end` (or `@step(start=True/end=True)`); `self.next` is the literal last statement; `if __name__ == "__main__": F()`; step names `[a-z0-9_]`, not `name/next/input/index/cmd`; run with `python f.py run`, check with `show`; import heavy libs inside steps | D T1; C lint; G P6 |
| 2 | "Save intermediate results so later steps (and I) can use them" | P0 | (in 1) | only picklable data on `self`; keep clients and connections as locals; library-native bytes for models; `__x` not persisted, `_x` hidden; can't assign `self.name`/`index`/`input` | D T2; C attrs; G P5 |
| 3 | "Run these two computations in parallel, then combine them" (static branch) | P0 | yes | **a join starts with an empty `self`**; every split joined; `def join(self, inputs)`; `inputs.a.x`; a join can't also be a split (add a step) | D T3; C lint, task.py; G P1, P3 |
| 4 | "Process each of these files/items in parallel and aggregate" (foreach) | P0 | yes | `foreach="name"` string; target must be a non-empty **list** (a set causes dupes/skips; an empty list is an error); `self.input`/`self.index`; at least one step between split and join; join gives `[i.x for i in inputs]`; more than 100 splits needs `--max-num-splits`; `--max-workers` defaults to 16 | D T4; C flowspec, lint; G P11 |
| 5 | "Join branches without copying every variable by hand" (merge_artifacts) | P0 | (in 3/4) | set conflicting names first, then `merge_artifacts(inputs, exclude=[...])`; include and exclude are mutually exclusive; join-only; foreach outputs always conflict, so collect them | D T6; C merge; G P1, P2 |
| 6 | "Grid search: for each dataset, for each model…" (nested foreach) | P1 | yes | one join per level, inner first; `self.foreach_stack()` is a method; nested is allowed (linter allows it by default); no complete example in the docs, so we write one | D T5; C graphs nested_foreach |
| 7 | "Only run step X if the data is big / pick a path based on a value" (conditional) | P0 | yes | **never `self.next` inside `if/else`**; `self.next({"a": self.a, "b": self.b}, condition="attr")`; keys are literals (str/int/bool) or `self.cfg.key`; a key for every possible value (RuntimeError otherwise); branches converge **without a join**; a conditional path can't go straight into a join; no `@catch` on a switch step; 2.18+ (switch syntax since 2.17.2) | D T7; C graph, lint; G P4 |
| 8 | "Repeat a step until it converges / agent loop" (recursion) | P1 | yes | self-edge via switch only (single step); `getattr(self, "x", 0)` on the first pass or init in the previous step; one task per iteration; resume restarts from the last good iteration; recursion inside foreach is supported (we write the example) | D T8; C graphs recursive_*; bool keys verified |
| 9 | "Make learning rate / dataset path configurable from the CLI" (Parameters) | P0 | yes | class-level `Parameter`; type from default (str/int/float/bool/`JSONType`); `separator=` gives a list; read-only (`self.p = ...` fails at runtime); can't depend on other Parameters, so derive in `start`; reserved names (`tags`, `namespace`, …); JSON default as a string; `METAFLOW_RUN_<NAME>` env override | D T9; C params; G P9 |
| 10 | "Load settings from a JSON/YAML/TOML file and use them for resources/retries too" (Config) | P1 | yes | `Config("cfg", default="cfg.json")`; YAML via `parser=yaml_parser` (built in, verified); step decorators take `cfg.key` directly; flow decorators need `config_expr("cfg.key")`; `--config cfg file` goes **before** `run`; read-only; resolved before Parameters, so it can set Parameter defaults; not changeable on resume; `ConfigValue.to_dict()` before storing | D T12-14; C config; G P10 |
| 11 | "Which should I use: Parameter, Config, or artifact?" | P1 | (rubric) | Parameter = per-run CLI/UI/event values; Config = static, deploy-time, configures decorators; artifact = computed data | D T12/T14 decision tree |
| 12 | "Include this local CSV as an input" (IncludeFile) | P2 | no | `IncludeFile("data", default="data.csv", is_text=True)`; becomes an immutable artifact; prefer it over reading relative paths (packaging) | D T11; C includefile |
| 13 | "Get the run id / task id / retry count inside a step" (`current`) | P1 | (in others) | `from metaflow import current`; only during execution; `current.card` / `current.project_*` / `current.trigger` need their decorator; `current.origin_run_id` on resume; don't use `script_name` or `current.tags` | D T16; C deprecated |

## Robustness and dependencies (deep)

| # | User request | Pri | Eval? | Must-know pitfalls | Evidence |
| --- | --- | --- | --- | --- | --- |
| 14 | "Retry this flaky API call step" | P1 | yes | `@retry(times=3, minutes_between_retries=0..)`; max `times=4`; `times=0` for non-idempotent steps; artifacts from failed attempts are invisible; decorators go **above** `@step`; `--with retry` | D T19; C MAX_ATTEMPTS (verified) |
| 15 | "Let some items fail without killing the run" (@catch) | P1 | yes | `@catch(var="err")` on the **per-item** step (not on the foreach-split step, not on a switch); downstream check `if inp.err:`; happy-path artifacts are missing; exclude `err` from `merge_artifacts`; order `@catch` > `@retry` > `@step` | D T20; C catch guards, tests; G P2, P11, P12 |
| 16 | "Kill a step that hangs" (@timeout) | P2 | no | cumulative `seconds/minutes/hours`; counts as an exception (retry and catch apply); no flow-level timeout; Unix-only | D T21; G P12 |
| 17 | "Notify me when the flow fails/succeeds" (@exit_hook) | P2 | no | flow-level `@exit_hook(on_error=[fn], on_success=[fn])`; no artifacts, no @pypi; `run` may be None; local and Argo only; 2.16+ | D T22 |
| 18 | "This step needs pandas 2.x / torch" (@pypi/@conda) | P1 | yes (lint-only ok) | `@pypi(packages={"pandas": "2.2.2"}, python="3.11.9")` or `@pypi_base`; `python f.py --environment=pypi run` (option goes **before** `run`); env is clean (only declared packages; image packages are lost); import inside steps; pin exact versions; use `packages=`, not legacy `libraries=`; micromamba auto-installs; `--environment=uv` exists | D T24; C pypi, deprecated; G P6 |
| 19 | "Give this step 4 CPUs / a GPU / 16GB" (@resources) | P1 | (rubric) | `@resources(cpu=, gpu=, memory=MB)` is portable and **ignored locally**; `@kubernetes`/`@batch` in code force remote; prefer `run --with kubernetes` | D T23; G P14 |
| 20 | "Split my flow across modules / read a SQL/YAML file" (packaging) | P2 | no | all `.py` under the flow dir are packaged; non-.py files need `--package-suffixes`; use relative paths; sibling dirs need symlinks | D T25; G P15 |

## Inspect, test, debug (deep)

| # | User request | Pri | Eval? | Must-know pitfalls | Evidence |
| --- | --- | --- | --- | --- | --- |
| 21 | "Load the model from my last successful run in a notebook" (Client) | P0 | yes | `Flow("F").latest_successful_run.data.x` (`latest_run` may be failed or running); `run["step"].task.data`; iterate the step for foreach tasks; namespace defaults to the user, so use `namespace(None)` inside steps, not at module level (#2734); the client finds `.metaflow` from the cwd upward | D T26; C client; G P17 |
| 22 | "Write a pytest test for my flow" (Runner) | P0 | yes | **don't instantiate FlowSpec in tests**; `with Runner("f.py", cwd=...).run(alpha=1) as r: r.run.data...`; **check `r.status`/`r.run.successful`, since a failure doesn't raise**; one FlowSpec per file; unit-test logic as plain functions; params by CLI name | D T27; C runner; G P7, P8 |
| 23 | "Run my flow from a Python script / notebook" (Runner/NBRunner) | P1 | (in 22) | context manager or `cleanup()`; `decospecs=` for `--with`; `NBRunner(Flow).nbrun()` with the whole flow in one cell and no `__main__` block | D T27-28; C nbrun |
| 24 | "My run failed at step 5, fix it and continue" (resume) | P1 | yes | `python f.py resume [step] [--origin-run-id N]` (prefer explicit); earlier successful steps are reused even if their code changed; can't change Parameters or Configs; `current.origin_run_id`; `Runner.resume()` | D T29; C resume tests; G P16 |
| 25 | "Iterate on one step quickly without rerunning everything" (spin) | P2 | no | `python f.py spin <step>` (2.19+); not persisted unless `--persist`; inputs from the latest run; no remote; may misbehave with conditionals; `Runner(...).spin(pathspec, persist=True)` in tests | D T30; C spin |
| 26 | "Add a report/chart to my step" (@card) | P1 | yes | `@card` above `@step`; `current.card.append(Markdown/Table/Image/VegaChart)`; unique `id` per stacked card with `current.card["id"]`; `card view <step>`; dynamic: `refresh_interval` + `current.card.refresh()` every few seconds | D T17-18; G P19 |
| 27 | "Debug a failing step" | P2 | (rubric) | read logs with `python f.py logs run/step`; `task.exception`/`task.stderr`; `resume`; `--max-workers 1` for debuggers; spin | D T29; G #89 |

## Composition (deep, advanced)

| # | User request | Pri | Eval? | Must-know pitfalls | Evidence |
| --- | --- | --- | --- | --- | --- |
| 28 | "Write a decorator that times/logs every step" (custom step decorator) | P2 | no (cut at review) | `@user_step_decorator` generator `(step_name, flow, inputs=None, attributes=None)`; yield once; `yield {}` skips; above `@step` or `--with mod.deco`; can't change the `self.next` target | D T31; C user_decorators; G P13 |
| 29 | "Add @retry to every step / shared base flow for my team" (mutators, inheritance) | P2 | no | `FlowMutator` with `init` (not `__init__`), `mutate(mutable_flow)`, `step.add_decorator("retry", deco_kwargs=..., duplicates=step.IGNORE)`; params added only in `pre_mutate`; can't add steps; base classes in a **separate module** (Runner) | D T32; C mutators, inheritance |

## Light-ref only

| # | User request | Must-know | Evidence |
| --- | --- | --- | --- |
| L1 | "Run this step on Kubernetes/Batch with a GPU" | needs a deployed stack; `--with kubernetes` or `@kubernetes(gpu=1, image=)`; non-.py files need `--package-suffixes` | D L1; G P14, P15, #489 |
| L2 | "Deploy to Argo / Step Functions" | `python f.py argo-workflows create/trigger`; `Deployer`; conditionals and recursion are unsupported on SFN/Airflow/Kubeflow; Configs and deploy-time Parameters are frozen at create | D L2 |
| L3 | "Run nightly" | `@schedule(daily=True | cron=...)`, only when deployed | D L3 |
| L4 | "Start when an event fires / when flow A finishes" | `@trigger(event=)`, `@trigger_on_finish(flow=)`; no effect locally; `--trigger A/123` to test | D L4, L5 |
| L5 | "Separate dev/prod deployments" | `@project(name=)`, `--branch`, `--production` | D L6 |

## Negative (should NOT trigger the skill), for evals

1. "Write an Airflow DAG that loads a CSV into Postgres daily"
2. "Clean this pandas DataFrame and plot a histogram" (plain script)
3. "Write a Prefect flow with two tasks"
4. "Set up MLflow experiment tracking for my sklearn script"

## Proposed P0 "hard rules" for SKILL.md (from the inventory)

1. `self.next(...)` is the last statement of every non-end step. Never branch with `if/else`; use `condition=`.
2. A join step's `self` starts empty. Reassign or `merge_artifacts(inputs, exclude=[...])`. Collect per-branch values first.
3. Every split (static or foreach) gets exactly one join, nested in order. Switches need none, but a conditional path can't go directly into a join.
4. `foreach=` takes the attribute *name* as a string, pointing to a non-empty list.
5. Only picklable data on `self`. Parameters, Configs, and class attributes are read-only.
6. Decorators go above `@step`. `@catch` is never on a foreach-split or switch step.
7. Import heavy or optional packages inside steps. With `@pypi`/`@conda`, pass `--environment=pypi` before `run`.
8. `@resources` for sizing (portable). Don't hard-code `@kubernetes`/`@batch` for local work.
9. Test with `Runner` and check `.status`/`.run.successful`. Never instantiate a FlowSpec directly.
10. Read results with `latest_successful_run`, and mind namespaces and the cwd's `.metaflow`.

## Questions for the reviewer

1. Is anything missing from Outerbounds customer or Slack experience (e.g. secrets, S3 datatools, checkpoint)? Currently out of scope.
2. Agree on cutting `@exit_hook`, spin, and packaging to P2 (reference only, no eval prompts)?
3. Agree on the 15 eval tasks marked "yes"? (#1, 3, 4, 6, 7, 8, 9, 10, 14, 15, 18, 21, 22, 24, 26, 28: 16 tasks, so one could be dropped.)
