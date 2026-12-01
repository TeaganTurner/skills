# Recipes (brief)

Start commands that bind correctly, by framework. Each goes in `commands:`, or after `--`
on the CLI.

| Framework | Command | `port` |
| --- | --- | --- |
| FastAPI | `uvicorn main:app --host 0.0.0.0 --port 8000` | 8000 |
| FastAPI, several workers | `gunicorn main:app -k uvicorn.workers.UvicornWorker --workers 2 --bind 0.0.0.0:8000 --timeout 0` | 8000 |
| Flask | `gunicorn app:app --bind 0.0.0.0:8000`, or `python app.py` with `app.run(host="0.0.0.0", port=8000)` | 8000 |
| Streamlit | `streamlit run app.py --server.address 0.0.0.0 --server.port 8501 --server.headless true` | 8501 |
| Gradio | `python app.py` with `demo.launch(server_name="0.0.0.0", server_port=7860)` | 7860 |
| vLLM | `vllm serve "$MODEL_NAME" --host 0.0.0.0 --port 8000` (image `vllm/vllm-openai`, `no_deps: true`) | 8000 |
| OpenWebUI | `open-webui serve --host 0.0.0.0 --port 8080` | 8080 |
| MLflow | `mlflow server --host 0.0.0.0 --port 5000 --backend-store-uri …` | 5000 |

Add each framework's packages to the dependency source (`uvicorn`, `gunicorn`,
`streamlit`, …).

## Framework notes

- **Streamlit:** settings normally in `.streamlit/config.toml` never ship (hidden
  directory). Pass them as `--server.*`/`--theme.*` flags. Use `auth.type: Browser`.
- **vLLM:**
  - Use a GPU pool, plus `shared_memory`, `disk` for the weights, and an `HF_TOKEN`
    secret for gated models.
  - `--max-model-len` keeps the KV cache within one GPU.
  - Raise `--deployment-timeout` for the first start.
  - The full config is in examples/vllm-gpu/.
- **OpenWebUI:** put the OpenAI key in a secret integration (`OPENAI_API_KEY`), never in
  `environment`.

## Observability and tooling apps

Outerbounds' inference-examples repository shows these as deployments:

| App | Shape |
| --- | --- |
| MLflow tracking server | `persistence: postgres` (unverified, see urls-persistence-projects.md); `BrowserAndApi`; `replicas.fixed: 1`; start script ships via `package.suffixes` including `.sh` |
| Evidently UI | Same shape as MLflow |
| Datadog agent | `image: datadog/agent`, `no_deps: true`, `skip_code_package: true`, `DD_API_KEY` from a secret, API auth; flows send traces to the app's `internal_url` |

These are listed as patterns only. They weren't verified for this skill.
