# Dependencies, code packaging, and @resources

## Imports

- At the top of the file, import only `metaflow` and the standard library, plus anything
  that is installed everywhere the flow runs.
- Import heavy or step-specific libraries **inside the step** that uses them. That keeps
  `python flow.py show/check` working, and it's required with `@pypi`/`@conda`, where each
  step only sees its own declared packages.

## @pypi / @conda (isolated, reproducible environments)

```python
from metaflow import FlowSpec, pypi, pypi_base, step

@pypi_base(python="3.11.9", packages={"pandas": "2.2.2"})   # default for all steps
class F(FlowSpec):
    @pypi(packages={"scikit-learn": "1.5.1"})              # added on top for this step
    @step
    def train(self):
        import pandas as pd
        from sklearn.linear_model import Ridge
        ...
```

Run with the environment flag. It's a top-level option, so it goes **before** `run`:

```bash
python flow.py --environment=pypi run      # for @pypi / @pypi_base
python flow.py --environment=conda run     # for @conda / @conda_base
```

- **Clean environments.** A step sees only the packages declared for it, plus Metaflow.
  Packages installed in your local env or a container image are **not** visible.
- **Pin exact versions** (`"2.2.2"`). If you set `python=`, give a full version (`"3.11.9"`).
  Leave `python=` out to use the current interpreter's version.
- **Flow vs step level.** `@pypi_base` / `@conda_base` set flow-wide defaults, and a step-level
  `@pypi` / `@conda` adds packages to them. `@pypi(disabled=True)` opts a step out.
- **Conda specifics.** `@conda(packages={"pytorch::pytorch": "2.3.0"})` picks a channel.
  `libraries=` is a legacy alias; write `packages=`.
- **First run.** Resolving the environment takes a while. Environments are cached afterwards.
  Metaflow downloads micromamba automatically if it isn't installed.
- **Artifacts and packages.** If a step stores a pandas DataFrame as an artifact, every step
  that reads it also needs pandas declared.
- **uv projects.** `python flow.py --environment=uv run` uses the project's
  `pyproject.toml` / `uv.lock`.
- **Mac vs Linux.** When resolving on a Mac for Linux remote tasks fails on `__glibc`, set
  `CONDA_OVERRIDE_GLIBC=2.17`.
- **Config-driven dependencies.**
  `@pypi_base(packages=config_expr("cfg.packages"))`, or use the built-in parsers:
  `Config("reqs", default="requirements.txt", parser=requirements_txt_parser)` with
  `@pypi_base(**reqs)`.

If you don't need isolation (a quick local script with packages already installed), skip
`@pypi` entirely. Don't add it just in case.

## Code packaging (multi-file projects)

When a flow runs remotely or is deployed, Metaflow packages these files:

- every `.py` file in the flow file's directory and its subdirectories
- only files with suffixes `.py`, `.R` and `.RDS` by default

Other files need extra handling:

- Other file types, like SQL or YAML, need `python flow.py --package-suffixes=.sql,.yaml run`.
  Alternatively, load them with `Config` or `IncludeFile`.
- Code in sibling directories isn't included. Move the flow up a level, or symlink the
  shared package into the flow's directory.
- Refer to packaged files with paths relative to the flow file
  (`os.path.dirname(__file__)`), not absolute paths.
- To inspect the package, run `python flow.py package list`.

Locally, all of this works by accident, because the files are simply on disk. Design for the
package anyway.

## @resources (portable sizing)

```python
@resources(cpu=4, memory=16000, gpu=1)   # memory in MB
@step
def train(self):
    ...
```

- `@resources` declares requirements. It **has no effect on local runs**. It's applied when
  the step runs on Kubernetes or Batch, through `--with kubernetes` / `--with batch`, or in
  a deployment.
- Prefer `@resources` in code plus `--with kubernetes` at run time. If you hard-code
  `@kubernetes`/`@batch` on a step, that step always runs remotely and needs a configured
  cloud stack.
- For parallelism inside a single task, use
  `from metaflow import parallel_map; parallel_map(fn, items)`.

See `remote-and-production.md` for running on cloud compute.
