"""Offline probe of outerbounds app config validation (Phase 1, Task 10/11).
Runs with an empty METAFLOW_HOME and the remote-config bypass. No network expected."""
import os, sys, json, tempfile, textwrap, traceback

os.environ["__REMOTE_CONFIG_HAS_BEEN_RESOLVED__"] = "{}"
os.environ["APPS_CLI_LOADING_IN_OUTERBOUNDS"] = "true"

from metaflow_extensions.outerbounds.plugins.apps.core.app_config import AppConfig  # noqa

WORK = tempfile.mkdtemp(prefix="obprobe-")
os.chdir(WORK)


def run(label, yaml_text, cli=None):
    path = os.path.join(WORK, "c.yaml")
    with open(path, "w") as f:
        f.write(textwrap.dedent(yaml_text))
    try:
        cfg = AppConfig.from_file(path)
        if cli is not None:
            cfg.update_from_cli_options(cli)
        cfg.commit()
        d = cfg.to_dict()
        print(f"[OK]   {label}: " + json.dumps(d, default=str, sort_keys=True))
    except Exception as e:  # noqa
        msg = str(e).split("\n\tThis configuration is set via")[0].replace("\n", " | ")
        msg = " ".join(msg.replace("The configuration is invalid.", "").replace("Exception:", "").replace("|", " ").split())
        msg = msg if len(msg) <= 90 else msg[:89] + "…"  # short error strings only (D21)
        print(f"[FAIL] {label}: {type(e).__name__}: {msg}")


base = "name: probe-app\nport: 8000\n"
run("minimal", base)
run("auth BrowserAndAPI (docs spelling)", base + "auth:\n  type: BrowserAndAPI\n")
run("auth BrowserAndApi (schema spelling)", base + "auth:\n  type: BrowserAndApi\n")
run("auth api lowercase", base + "auth:\n  type: api\n")
run("memory 40G (tutorial-2)", base + "resources:\n  memory: '40G'\n")
run("memory 4gi lowercase", base + "resources:\n  memory: '4gi'\n")
run("memory bare 512", base + "resources:\n  memory: 512\n")
run("disk bare 20", base + "resources:\n  disk: 20\n")
run("cpu 500m", base + "resources:\n  cpu: 500m\n")
run("gpu 1 int", base + "resources:\n  gpu: 1\n")
run("ephemeralStorage (tutorial-2/4)", base + "resources:\n  ephemeralStorage: '50G'\n")
run("shared_memory 2GB", base + "resources:\n  shared_memory: '2GB'\n")
run("port as string", "name: probe-app\nport: '8000'\n")
run("name uppercase", "name: Probe_App\nport: 8000\n")
run("missing port", "name: probe-app\n")
run("fixed + min/max", base + "replicas:\n  fixed: 2\n  min: 1\n  max: 3\n")
run("max without min", base + "replicas:\n  max: 3\n")
run("min 0 max 3 (scale to zero)", base + "replicas:\n  min: 0\n  max: 3\n")
run("min only", base + "replicas:\n  min: 2\n")
run("no replicas -> default", base)
run("requirements + pypi", base + "dependencies:\n  from_requirements_file: requirements.txt\n  pypi:\n    numpy: ''\n")
run("pypi + conda", base + "dependencies:\n  pypi:\n    numpy: ''\n  conda:\n    numpy: ''\n")
run("no_deps without image", base + "no_deps: true\n")
run("url_slug + generate_static_url", base + "url_slug: my-app\ngenerate_static_url: true\n")
run("url_slug starts c-", base + "url_slug: c-app\n")
run("persistence typo key (peristence)", base + "peristence: postgres\n")
run("persistence Postgres capitalized", base + "persistence: Postgres\n")
run("package.src_path (singular, tutorials)", base + "package:\n  src_path: ./\n  suffixes: ['.yaml']\n")
run("tags as strings (CLI docs)", base + "tags:\n  - team:ml\n")
run("tags as dicts (tutorials)", base + "tags:\n  - team: ml\n")
run("typo key 'resource'", base + "resource:\n  cpu: '4'\n")
run("env bool", base + "environment:\n  DEBUG: true\n  N: 5\n")

# CLI merge behavior
run("file commands + CLI commands", base + "commands:\n  - python app.py\n", {"commands": ["python other.py"]})
run("file env + CLI env", base + "environment:\n  A: '1'\n  B: '2'\n", {"environment": {"B": "cli"}})
run("file secrets list + CLI secret (no network? secrets validated)", base, {"tags": [{"k": "v"}]})
run("file tags + CLI tags append", base + "tags:\n  - team: ml\n", {"tags": [{"env": "prod"}]})
run("file cpu + CLI cpu override", base + "resources:\n  cpu: '2'\n", {"cpu": "4"})
run("file requirements + CLI requirements", base + "dependencies:\n  from_requirements_file: a.txt\n", {"dep_from_requirements": "b.txt"})
