# Dependencies, images and packaging

## Dependencies: pick exactly one source

| Source | Config | Notes |
| --- | --- | --- |
| `requirements.txt` at the top of the app folder | nothing, or `from_requirements_file: requirements.txt` | Auto-detected when no source is set. A `pyproject.toml` in the same folder takes precedence. |
| `pyproject.toml` | `from_pyproject_toml: pyproject.toml` | Only `[project].dependencies` is read. Poetry-style `[tool.poetry]` gives nothing to install. |
| A few packages | `pypi: {fastapi: "0.115.0", uvicorn: ""}` | Exact version, or `""` for any. |
| Conda packages | `conda: {numpy: "1.26.4"}` | Not together with `pypi`. |

```yaml
dependencies:
  python: "3.12"
  pypi:
    fastapi: "0.115.0"
    uvicorn: ""
```

- Combining sources fails: requirements with pyproject, or pypi/conda with a file, or pypi
  with conda.
- **There are no `--pypi`/`--conda` CLI flags.** Use the config file.
  `--dep-from-requirements` and `--dep-from-pyproject` exist, but fail if the file sets the
  same key.
- **Pin `python`.** Without it, the image is built with the Python version of the machine
  you deploy from. `requires-python` in pyproject and `python==` lines are not used for
  this.
- Requirements lines must be plain PEP 508 (`name==1.2`). `-r`, `--index-url` and most `-e`
  lines fail. Environment markers aren't supported.
- The platform adds its own pins (for example `requests`, and `boto3` on S3 platforms),
  which take precedence over yours for those packages.
- Images are built by Fast Bakery and cached per app in `.ob_apps/<name>/`.

## Custom images

| Want | Config |
| --- | --- |
| Your image, plus your packages baked on top | `image: my-registry/img:tag` plus one dependency source |
| Your image exactly as-is | `image: …` plus `no_deps: true` |
| Image as-is with its own entrypoint (no command) | `image: …`, `no_deps: true`, no `commands` |
| Image only, no code uploaded (agents, sidecars) | `image: …`, `no_deps: true`, `skip_code_package: true` |

```yaml
image: registry.hub.docker.com/vllm/vllm-openai:latest
no_deps: true
commands:
  - python3 -m pip install --no-cache-dir 'mistral-common[audio]'
  - vllm serve "$MODEL_NAME" --host 0.0.0.0 --port 8000
environment:
  MODEL_NAME: mistralai/Voxtral-Mini-4B-Realtime-2602
```

- **Prebuilt framework images (vLLM, TGI, Triton) need `no_deps: true`.** Baked packages
  land on `PYTHONPATH` ahead of the image's own and can break it (for example "Error
  importing numpy").
- Keep `requirements.txt` and `pyproject.toml` out of such folders, or rename client-side
  files (`client-requirements.txt`). Install server extras with the image's pip as a
  `commands` step, as above.
- `skip_code_package` requires `no_deps`.
- Pin image tags in production rather than `:latest`.

## Which files ship

The code package is built from the folder you run `deploy` in (or `package.src_paths`),
keeping relative paths.

- **Default file types:** `.py .txt .yaml .yml .json .html .css .js .jsx .ts .tsx .md .rst`.
- **Not shipped by default:**
  - `.toml` (so `pyproject.toml` and `.streamlit/config.toml`)
  - `.sh`, `.csv`, `.parquet`, `.sql`, `.pkl`, `.pt`, `.safetensors`, `.onnx`, `.ipynb`
  - images and fonts
- **Never shipped:** anything under a hidden directory (`.streamlit/`, `.venv/`,
  `.ob_apps/`).
- **Shipped even though you might expect it excluded:** `.gitignore` is not honoured, so a
  non-hidden `venv/` or `node_modules/` gets packaged. Keep them out of the app folder.
- **`package.suffixes` replaces the default list:**

```yaml
package:
  suffixes: [".py", ".txt", ".csv", ".sql"]   # keep .py/.txt, add .csv/.sql
```

  `suffixes: [".csv"]` alone ships **no Python**, and the app crashes at start.
- **`src_paths`:**
  - Each directory's contents land at the package root.
  - Several directories are merged into one root, so same-named files collide.
  - Paths are relative to the **current directory**, not the config file's location.
  - Write `./` or an absolute path, never `.`: `.` turns `app.py` into `apppy`.
- **Large model weights** shouldn't ship in the code package. Download them at startup in
  a `commands` step (examples/multi-step-with-data/ shows the pattern), or bake them into
  your image.
- **Streamlit settings** that would live in `.streamlit/config.toml` (a hidden directory,
  never shipped) should be passed as flags on the `streamlit run` command instead.
