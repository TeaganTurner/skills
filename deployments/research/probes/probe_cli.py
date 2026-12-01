"""Offline probe: parse real `outerbounds app deploy` argv with the real click command
(make_context only; the callback is never invoked), then merge + validate like the CLI does."""
import os, sys, json, tempfile, textwrap, shlex

os.environ["__REMOTE_CONFIG_HAS_BEEN_RESOLVED__"] = "{}"
os.environ["APPS_CLI_LOADING_IN_OUTERBOUNDS"] = "true"

from outerbounds.apps.cli import deploy, parse_cli_commands  # noqa
from metaflow_extensions.outerbounds.plugins.apps.core.app_config import AppConfig  # noqa

WORK = tempfile.mkdtemp(prefix="obprobe-cli-")
os.chdir(WORK)
KEYS = ["name", "port", "commands", "environment", "tags", "secrets", "compute_pools",
        "resources", "auth", "replicas", "package", "dependencies", "no_deps", "image"]


def run(label, argv, yaml_text=None):
    if yaml_text is not None:
        with open("c.yaml", "w") as f:
            f.write(textwrap.dedent(yaml_text))
    try:
        ctx = deploy.make_context("deploy", list(argv))
        opts = dict(ctx.params)
        command = opts.pop("command", ())
        opts["commands"] = parse_cli_commands(command)
        cfg_file = opts.pop("config_file", None)
        if cfg_file:
            cfg = AppConfig.from_file(cfg_file)
            cfg.update_from_cli_options(opts)
        else:
            cfg = AppConfig.from_cli(opts)
        cfg.commit()
        d = cfg.to_dict()
        print(f"[OK]   {label}: " + json.dumps({k: d.get(k) for k in KEYS}, default=str))
    except SystemExit as e:
        print(f"[EXIT] {label}: SystemExit {e.code}")
    except Exception as e:  # noqa
        msg = str(e).split("\n\tThis configuration is set via")[0].replace("\n", " | ")
        msg = " ".join(msg.replace("The configuration is invalid.", "").replace("Exception:", "").replace("|", " ").split())
        msg = msg if len(msg) <= 90 else msg[:89] + "…"  # short error strings only (D21)
        print(f"[FAIL] {label}: {type(e).__name__}: {msg}")


print("deploy params:", sorted(p.name for p in deploy.params))
print("deploy opts:", sorted(o for p in deploy.params for o in getattr(p, "opts", [])))
run("basic --", shlex.split("--name a --port 8000 -- python main.py --arg1 v1"))
run("--compute-pools comma", shlex.split("--name a --port 8000 --compute-pools p1,p2 -- python m.py"))
run("--compute-pools repeated", shlex.split("--name a --port 8000 --compute-pools p1 --compute-pools p2 -- python m.py"))
run("--package-suffixes comma", shlex.split("--name a --port 8000 --package-suffixes .sql,.yaml -- python m.py"))
run("--package-suffixes repeated", shlex.split("--name a --port 8000 --package-suffixes .sql --package-suffixes .yaml -- python m.py"))
run("--env json-ish", shlex.split("--name a --port 8000 --env DEBUG=true --env N=5 --env S=hello -- python m.py"))
run("--tag colon (docs)", shlex.split("--name a --port 8000 --tag team:ml -- python m.py"))
run("--tag equals", shlex.split("--name a --port 8000 --tag team=ml -- python m.py"))
run("--pypi flag (docs)", shlex.split("--name a --port 8000 --pypi numpy==1.24 -- python m.py"))
run("--auth-type BrowserAndAPI", shlex.split("--name a --port 8000 --auth-type BrowserAndAPI -- python m.py"))
run("--memory 8G", shlex.split("--name a --port 8000 --memory 8G -- python m.py"))
run("--fixed-replicas + --min-replicas", shlex.split("--name a --port 8000 --fixed-replicas 2 --min-replicas 1 -- python m.py"))
run("no command at all", shlex.split("--name a --port 8000"))
cfg = "name: a\nport: 8000\ncommands:\n  - python app.py\nenvironment:\n  A: '1'\n  B: '2'\ntags:\n  - team: ml\n"
run("file + --env override", shlex.split("--config-file c.yaml --env B=cli --env C=3"), cfg)
run("file + --tag append", shlex.split("--config-file c.yaml --tag env=prod"), cfg)
run("file + --port override", shlex.split("--config-file c.yaml --port 9000"), cfg)
run("file commands + -- command", shlex.split("--config-file c.yaml -- python other.py"), cfg)
run("file + --dep-from-requirements", shlex.split("--config-file c.yaml --dep-from-requirements r.txt"), cfg)
