"""Offline probe 3: command joining, package suffix defaults, env stringification."""
import os, json, inspect, tempfile, shlex

os.environ["__REMOTE_CONFIG_HAS_BEEN_RESOLVED__"] = "{}"
os.environ["APPS_CLI_LOADING_IN_OUTERBOUNDS"] = "true"

from outerbounds.apps.cli import parse_cli_commands, deploy  # noqa
from metaflow_extensions.outerbounds.plugins.apps.core.code_package import code_packager as cp  # noqa
from metaflow_extensions.outerbounds.plugins.apps.core import capsule as cap  # noqa

print("== parse_cli_commands (argv after --) ==")
for argv in ['python main.py --arg1 "value with space"',
             '"python a.py && python b.py"',
             'bash -c "python a.py && python b.py"',
             'streamlit run app.py --server.port 8501']:
    toks = tuple(shlex.split(argv))
    print(f"  {argv!r:48} -> {parse_cli_commands(toks)}")

print("== deploy without -- : option swallowing ==")
for argv in ["--name a --port 8000 python app.py --port 9000",
             "--name a --port 8000 streamlit run app.py --server.port 8501"]:
    try:
        ctx = deploy.make_context("deploy", shlex.split(argv))
        print(f"  {argv!r}: port={ctx.params['port']} command={ctx.params['command']}")
    except Exception as e:  # noqa
        print(f"  {argv!r}: {type(e).__name__}: {e}")

print("== code packager defaults ==")
for name in dir(cp):
    v = getattr(cp, name)
    if isinstance(v, (list, tuple, set)) and v and all(isinstance(x, str) and x.startswith(".") for x in v):
        print(f"  {name} = {sorted(v)}")

# Real package of a temp dir: what files are included by default vs custom suffixes?
d = tempfile.mkdtemp(prefix="obpkg-")
for f in ["app.py", "requirements.txt", "config.yaml", "pyproject.toml", "start.sh", "model.pkl",
          "data.csv", "query.sql", ".hidden/x.py", "sub/util.py", "notebook.ipynb"]:
    p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write("x")
CP = cp.CodePackager
print("  CodePackager methods:", [m for m in dir(CP) if not m.startswith("__")])
src = inspect.getsource(CP)
for m in ["directory_walker", "_walk", "walk"]:
    if hasattr(CP, m):
        print("  has", m, inspect.signature(getattr(CP, m)))

print("== env stringification (capsule) ==")
src = inspect.getsource(cap)
i = src.find("environmentVariables")
print("  first ref at char", i)
