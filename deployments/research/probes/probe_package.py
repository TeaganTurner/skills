"""Offline probe 4: build the real code package bytes (no upload) and list members;
marshal environment variables the way the capsule payload does."""
import os, io, tarfile, tempfile, json

os.environ["__REMOTE_CONFIG_HAS_BEEN_RESOLVED__"] = "{}"
os.environ["APPS_CLI_LOADING_IN_OUTERBOUNDS"] = "true"

from metaflow_extensions.outerbounds.plugins.apps.core.code_package.code_packager import (  # noqa
    CodePackager, DEFAULT_FILE_SUFFIXES)
from metaflow_extensions.outerbounds.plugins.apps.core.capsule import CapsuleInput  # noqa
from metaflow_extensions.outerbounds.plugins.apps.core.app_config import AppConfig  # noqa

d = tempfile.mkdtemp(prefix="obpkg-")
files = ["app.py", "requirements.txt", "config.yaml", "pyproject.toml", "start.sh", "model.pkl",
         "data.csv", "query.sql", ".hidden/x.py", "sub/util.py", "notebook.ipynb", "weights.safetensors"]
for f in files:
    p = os.path.join(d, f)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write("x")


def members(suffixes):
    blob = CodePackager.default_package_create([d], suffixes or DEFAULT_FILE_SUFFIXES, {})
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        return sorted(n for n in t.getnames() if not n.startswith("INFO") and t.getmember(n).isfile())


print("default:            ", members(None))
print("suffixes .sql,.txt: ", members([".sql", ".txt"]))
print("suffixes .py,.sh,.yaml (tutorial-5):", members([".py", ".sh", ".yaml"]))

# src path spelled "." vs "./" vs absolute (agent claim: "." mangles arcnames via str.replace)
cwd = os.getcwd()
os.chdir(d)
for sp in [".", "./", d]:
    blob = CodePackager.default_package_create([sp], DEFAULT_FILE_SUFFIXES, {})
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        names = sorted(n for n in t.getnames() if t.getmember(n).isfile() and not n.startswith("INFO"))
    print(f"src_path {sp if sp != d else '<abs>'!r:8} -> {names}")
os.chdir(cwd)

# platform pins merged over user pins (dependencies.py:100-104)
import inspect
from metaflow_extensions.outerbounds.plugins.apps.core import dependencies as deps  # noqa
src = inspect.getsource(deps.bake_deployment_image)
i = src.find(".update(")
print("bake_deployment_image pin merge:", " ".join(src[max(0, i - 160):i + 60].split()))

# env marshalling
cfg = AppConfig.from_dict if hasattr(AppConfig, "from_dict") else None
p = os.path.join(d, "c.yaml")
open(p, "w").write("name: a\nport: 8000\ncommands: ['python app.py']\nenvironment:\n  DEBUG: true\n  N: 5\n  NONE: null\n  OBJ: {a: 1}\n  S: 'true'\n")
ac = AppConfig.from_file(p)
ac.commit()
print("env marshalled:", CapsuleInput._marshal_environment_variables(ac))
