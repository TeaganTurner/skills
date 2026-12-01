# Troubleshooting

Start with the logs:

```bash
outerbounds app logs --name my-endpoint
outerbounds app logs --name my-endpoint --worker-id my-worker-id --previous
outerbounds app info --name my-endpoint
```

## Deploy never becomes ready

Symptoms: the CLI prints "Workers are running. Waiting for … to be ready to serve
traffic...", then `AppReadinessException` with "❌ Timed out after 600s …". Requests
return 503 "no endpoints available for service".

**The workers run, but the platform never sees the app answering on `port`.** Causes, in
order of likelihood:
1. **Bind address:** the server listens on `127.0.0.1`/`localhost`. Fix:
   `--host 0.0.0.0`, `--server.address 0.0.0.0`, `app.run(host="0.0.0.0")`.
2. **Port mismatch** between `port:` and the server (Streamlit defaults to 8501, Flask to
   5000, vLLM and uvicorn to 8000). Pass the port explicitly in the command.
3. **Slow start:** model download or load takes longer than the timeout. Raise
   `--deployment-timeout 1800`, or use `--readiness-condition async` and watch
   `outerbounds app list` until it's Ready. Add an `HF_TOKEN` secret to avoid Hugging Face
   rate limits.
4. **The server isn't the last step in `commands`,** or an earlier step blocks forever.

## Crash loop

Symptom: "💥 Worker ID (…) is crashlooping", followed by log lines, then
`AppCrashLoopException`.

| Log shows | Cause | Fix |
| --- | --- | --- |
| `ModuleNotFoundError` | Package not in your dependency source, or `no_deps` with an image that lacks it | Add it to the one dependency source; for prebuilt images, install it in a `commands` step |
| `ImportError` inside a prebuilt image (numpy, torch) | Baked packages shadow the image's packages | `no_deps: true`; remove `requirements.txt`/`pyproject.toml` from the folder |
| `FileNotFoundError` for a data, model, `.sh` or `.toml` file | File type not packaged | `package.suffixes` including `.py`, `.txt` and the new type |
| `can't open file 'app.py'` | `suffixes` without `.py`, or `src_paths: ["."]` | Include `.py`; use `./` |
| `unbound variable` | `$VAR` in `commands` not set | Set it in `environment` or via `secrets` |
| CUDA / out-of-memory errors | Not enough GPU, memory or shared memory | `resources.gpu`, `memory`, `shared_memory`; a smaller context window or model |

## Config and CLI errors

See the validation message table in cli-and-config.md. The most common:

- `BrowserAndAPI` rejected: use `BrowserAndApi`.
- `16G` rejected: use `16Gi`.
- `No such option: --pypi`: put packages in `dependencies.pypi` in the config file.
- `CLI Overrides are not allowed for the following fields: commands`: the command goes
  either after `--` or in the file.
- `… is currently being upgraded`: another rollout is in progress. Wait, or
  `--force-upgrade` with agreement.
- `Deployment failed: […]: None`: a backend or API error without details. Retry. If it
  persists, check `outerbounds app info --name …` and the worker logs, and contact
  Outerbounds support.

## Silent problems (deploys fine, behaves wrong)

| Problem | Check |
| --- | --- |
| A setting has no effect | Misspelled or unknown key: compare against cli-and-config.md |
| A script gets an HTML login page | Browser auth. Switch to `API` or `BrowserAndApi` |
| Works locally, fails in a Kubernetes or Argo task with KeyError or 401 | Client reads only the config file. Use `SERVICE_HEADERS` (auth-and-endpoints.md) |
| `DEBUG == "true"` never matches | Unquoted YAML `true` arrives as `"True"` |
| Tiny disk or memory | Bare numbers mean MiB. Write `"100Gi"` |
| Never scales | `min` without `max` is a fixed count |
| Two pools became one | `--compute-pools a,b`. Repeat the flag |
| Old URL stopped working after recreate | Default URLs are generated. Use `generate_static_url` or `url_slug` |
