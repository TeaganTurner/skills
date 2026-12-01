"""Negative controls for scripts/verify_deployments.py: each mutated copy of an example
must FAIL the named check. Run: deployments/.venv/bin/python deployments/research/probes/probe_verifier_traps.py"""
import os
import shutil
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import verify_deployments as VD  # noqa: E402

EX = os.path.join(ROOT, "skills", "outerbounds-deployments", "examples")


def copy(name):
    d = os.path.join(tempfile.mkdtemp(prefix="trap-", dir=VD.SCRATCH), name)
    shutil.copytree(os.path.join(EX, name), d)
    return d


def edit(path, old, new):
    s = open(path).read()
    assert old in s, (path, old)
    open(path, "w").write(s.replace(old, new))


def result(folder, check):
    return [r for r in VD.verify_example_dir(folder) if r[0].endswith(":" + check)]


traps = []

# 1. suffixes that drop .py: validates, but the app can't start (P02)
d = copy("multi-step-with-data")
edit(os.path.join(d, "config.yaml"), '[".py", ".txt", ".csv", ".sql"]', '[".csv", ".sql"]')
traps.append(("suffixes drop .py -> serve", result(d, "serve")))

# 2. server binds 127.0.0.1 (P05)
d = copy("fastapi-endpoint")
edit(os.path.join(d, "config.yaml"), "--host 0.0.0.0", "--host 127.0.0.1")
traps.append(("bind 127.0.0.1 -> serve", result(d, "serve")))

# 3. unknown key silently ignored by the platform (P01)
d = copy("fastapi-endpoint")
edit(os.path.join(d, "config.yaml"), "resources:", "resource:")
traps.append(("typo key `resource:` -> config", result(d, "config")))

# 4. docs spelling of auth type (P13)
d = copy("ui-and-api")
edit(os.path.join(d, "config.yaml"), "type: BrowserAndApi", "type: BrowserAndAPI")
traps.append(("BrowserAndAPI -> config", result(d, "config")))

# 5. client without auth headers (P15)
d = copy("fastapi-endpoint")
edit(os.path.join(d, "client.py"), "headers=auth_headers(),", "")
traps.append(("client without x-api-key -> client", [r for r in VD.verify_example_dir(d) if ":client" in r[0]]))

# 6. comma-separated compute pools stay one bogus pool (P23) -> caught by expect
d = copy("cli-flask")
edit(os.path.join(d, "deploy.sh"), "--fixed-replicas 1", "--fixed-replicas 1 --compute-pools a,b")
with open(os.path.join(d, "deploy.sh"), "a") as f:
    pass
edit(os.path.join(d, "deploy.sh"), "# ships:", "# expect: compute_pools == ['a', 'b']\n# ships:")
traps.append(("--compute-pools a,b -> expect", result(d, "expect")))

# 7. `--` and config commands together (P07)
d = copy("fastapi-endpoint")
edit(os.path.join(d, "deploy.sh"), "--config-file config.yaml", "--config-file config.yaml -- python main.py")
traps.append(("-- plus config commands -> deploy", result(d, "deploy")))

# 8. disk bare number = MiB (P18) -> caught by expect
d = copy("vllm-gpu")
edit(os.path.join(d, "config.yaml"), 'disk: "100Gi"', "disk: 100")
edit(os.path.join(d, "deploy.sh"), "# expect: no_deps", '# expect: resources.disk == "100Gi"\n# expect: no_deps')
traps.append(("disk: 100 -> expect", result(d, "expect")))

# 9-12. docs check: bad snippets in markdown must fail
skill = os.path.join(tempfile.mkdtemp(prefix="trap-docs-", dir=VD.SCRATCH), "outerbounds-deployments")
os.makedirs(skill)
open(os.path.join(skill, "SKILL.md"), "w").write(
    "---\nname: outerbounds-deployments\ndescription: x\n---\n"
    "```yaml\nauth:\n  type: BrowserAndAPI\n```\n"
    "```yaml\nresources:\n  ephemeralStorage: 50Gi\n```\n"
    "```bash\nouterbounds app deploy --config-file c.yaml --pypi numpy==1.0\n```\n"
    "1. In a list:\n   ```bash\n   outerbounds app deploy --name a --port 8000 --tag team:ml -- python a.py\n   ```\n")
for r in VD.verify_docs(skill)[:4]:
    traps.append(("docs " + r[0], [r]))

bad = 0
for label, rs in traps:
    caught = bool(rs) and all(not ok for _, ok, _, _ in rs)
    bad += not caught
    detail = rs[0][2].splitlines()[0] if rs else "no result"
    print("%s  %-36s %s" % ("CAUGHT" if caught else "MISSED", label, detail[:110]))
print("\n%d traps, %d missed" % (len(traps), bad))
sys.exit(1 if bad else 0)
