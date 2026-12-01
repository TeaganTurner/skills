# Verification environment (Phase 0)

Recorded 2026-11-30.

## Pinned sources

| Source | Version |
| --- | --- |
| `metaflow-flows/sources/metaflow` | Metaflow `2.19.41` (`metaflow/version.py`) |
| `metaflow-flows/sources/metaflow-docs` | local clone, no version file; treat as "docs as of 2026-11" |

## venv

```bash
uv venv metaflow-flows/.venv --python 3.13
uv pip install --python metaflow-flows/.venv/bin/python -e metaflow-flows/sources/metaflow pytest
```

Installs `metaflow==2.19.41` (editable) plus boto3/botocore/requests. No pylint, so
`run` prints "Pylint not found, so extra checks are disabled." (harmless).

## Smoke test

`tutorials/00-helloworld/helloworld.py run`, run from a temp dir with `USERNAME` set,
completed `start -> hello -> end` successfully using the local metadata provider
and the local datastore (`.metaflow/` created in the cwd).

## micromamba (for @pypi / @conda examples)

- Not on PATH (`which micromamba mamba` returned nothing). Neither is `pylint`.
- Metaflow does not need it pre-installed: `metaflow/plugins/pypi/micromamba.py:66-89`
  lazily downloads micromamba into `$METAFLOW_HOME/micromamba` (default
  `~/.metaflowconfig/micromamba`) from `MICROMAMBA_URL`
  (`metaflow/plugins/pypi/utils.py:23`) the first time it's needed.
  `METAFLOW_PATH_TO_MICROMAMBA` overrides the binary location.
- Consequence for the verifier: `--environment=pypi` examples can run end to end when
  network access is available. Fall back to lint-only (`show`) when they can't.
- Consequence for the skill: users don't need to install micromamba by hand before
  using `@pypi`/`@conda` locally. **Confirmed 2026-11-30**: `examples/pypi_deps.py` ran
  end to end with `--environment=pypi` on a machine with no micromamba (54s first run,
  including the download and env resolution).

## Verifier

`metaflow-flows/.venv/bin/python scripts/verify_examples.py --skill metaflow-flows [--no-pypi] [--docs] [--only F]`. Copies
examples to a temp dir, so no `.metaflow/` lands in the repo. Requires `pytest` in the venv
(`uv pip install --python metaflow-flows/.venv/bin/python pytest`).

Found while writing examples: the order of `inputs` in a **static** branch join isn't the
order of the `self.next(...)` arguments ("mean+max" came back as "max+mean"). Never depend
on input order.
