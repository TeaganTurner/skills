# Example verification log

Command: `.venv/bin/python scripts/verify_examples.py [--no-pypi] [--docs]`, run against
Metaflow 2.19.41 (editable `sources/metaflow`), Python 3.13.7, macOS arm64.

## 2026-11-30, first runs (reconstructed from the session transcript)

| Run | Result | Notes |
| --- | --- | --- |
| 1, `--no-pypi` | 9/11 pass | `branch_join.py`: the expectation `model_name == "mean+max"` failed; it came back `"max+mean"`. The static-join `inputs` order doesn't follow `self.next()` argument order. Fixed by sorting in the example; the skill now says never to rely on `inputs` order. `pypi_deps.py`: lint mode ran `show` without `--environment=pypi` ("@pypi decorator requires --environment=conda or --environment=pypi"), a verifier bug; fixed by keeping the top-level options in lint mode. |
| 2, full | 11/11 pass | `pypi_deps.py` resolved a real `@pypi` env in 54.0s with no micromamba pre-installed (auto-download confirmed). |
| 3, `--no-pypi --only pypi_deps.py` | 1/1 pass | lint fallback works |
| 4, `--only custom_decorators.py` | pass | new example, then strengthened so the mutator-added `@retry` is exercised (fail once, succeed on retry) |
| 5, `--docs --no-pypi` | 13/14 | `references/client-and-runner.md` NBRunner block: "'NBRunner' requires an interactive Python environment". The verifier now only lints doc blocks with a real `if __name__ == "__main__":` guard, so notebook snippets are skipped. |
| 6, `--docs --no-pypi --only none` | 1/1 | doc lint only (`SKILL.md` minimal flow) |

## 2026-11-30, before the round-1 commit

```
PASS  branch_join.py                  1.0s  run
PASS  card_report.py                  1.2s  run
PASS  conditional_switch.py           0.7s  run
PASS  custom_decorators.py            1.0s  run
PASS  foreach_aggregate.py            1.0s  run
PASS  linear_flow.py                  0.7s  run
PASS  nested_foreach.py               1.4s  run
PASS  params_config_flow.py           0.8s  run
PASS  pypi_deps.py                   41.0s  pypi
PASS  recursion_loop.py               1.1s  run
PASS  retry_catch.py                  1.3s  run
PASS  test_flows.py                   3.0s  pytest
PASS  SKILL.md#block0                 0.1s  lint

13 checked, 0 failed
```

## Ad-hoc behavior checks (2026-11-30, temp dir, not part of the verifier)

| Check | Result |
| --- | --- |
| Bool switch keys `{True: self.loop, False: self.end}` with a bool condition artifact (recursion) | works: `loop` ran 3 times, then `end` |
| `resume` after a failure in `middle` | new run, `start` cloned, `current.origin_run_id` set |
| Origin metadata after `resume` | cloned task: `origin-task-id` and `origin-run-id`; re-executed task: only `origin-run-id` |
| `run --with custom_decorators.timed` (module-level `user_step_decorator`) | works |
| Top-level exports (`Config, config_expr, Runner, user_step_decorator, FlowMutator, StepMutator, inspect_spin, yaml_parser, requirements_txt_parser, parallel_map, ...`) | all importable; `get_cards` is in `metaflow.cards`, not `metaflow` |
