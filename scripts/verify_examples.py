#!/usr/bin/env python
"""Verify every example flow in a skill against the pinned Metaflow install.

Each example declares how it is verified with header comments:

    # verify: run [cli args]          -> python file.py run [args]; then check expects
    # verify: pypi [top-level args]   -> python file.py [args] (e.g. --environment=pypi run)
    # verify: lint                    -> python file.py show   (never executed)
    # verify: pytest                  -> python -m pytest file -q
    # verify-cmd: <cli args>          -> extra `python file.py <args>` that must exit 0
    # expect: <python expression>     -> evaluated against the latest run via the Client

In expectations, `<step>.<artifact>` reads an artifact from that step's (first) task,
`run` is the metaflow.Run, and `steps` is the set of step names that executed.

Examples are copied to a fresh temp dir, so local .metaflow state never leaks into
the repo. Markdown files can be scanned with --docs: every ```python block that
defines a complete flow (FlowSpec subclass + __main__) is linted with `show`.

Usage:
    python scripts/verify_examples.py --skill NAME [--only FILE] [--no-pypi] [--docs] [--out FILE]
(verifies skills/NAME/examples and the flows embedded in skills/NAME/**/*.md)

Example *folders* whose .sh carries `# verify:` headers are deployment examples and are
handled by scripts/verify_deployments.py (run with an interpreter that has `outerbounds`).
"""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOW_CLASS_RE = re.compile(r"^class\s+(\w+)\s*\(.*\bFlowSpec\b.*\)\s*:", re.M)
# Also allow subclasses of local base flows, e.g. `class MyFlow(BaseFlow):`
ANY_CLASS_RE = re.compile(r"^class\s+(\w+)\s*\(", re.M)


def env_for(tmp):
    env = dict(os.environ)
    env.update(
        {
            "METAFLOW_USER": "verifier",
            "USERNAME": "verifier",
            "METAFLOW_DEFAULT_METADATA": "local",
            "METAFLOW_DEFAULT_DATASTORE": "local",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


def parse_headers(path):
    spec = {"mode": None, "args": [], "cmds": [], "expects": []}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.startswith("# verify:"):
                parts = shlex.split(line[len("# verify:") :])
                spec["mode"], spec["args"] = parts[0], parts[1:]
            elif line.startswith("# verify-cmd:"):
                spec["cmds"].append(shlex.split(line[len("# verify-cmd:") :]))
            elif line.startswith("# expect:"):
                spec["expects"].append(line[len("# expect:") :].strip())
    return spec


def flow_name(path):
    with open(path, encoding="utf-8") as f:
        src = f.read()
    m = FLOW_CLASS_RE.search(src) or ANY_CLASS_RE.search(src)
    return m.group(1) if m else None


def sh(cmd, cwd, timeout):
    t0 = time.time()
    p = subprocess.run(
        cmd, cwd=cwd, env=env_for(cwd), capture_output=True, text=True, timeout=timeout
    )
    return p.returncode, p.stdout + p.stderr, time.time() - t0


def check_expectations(name, expects):
    """Runs in a subprocess with cwd = the temp dir holding .metaflow."""
    from metaflow import Flow, namespace

    namespace(None)
    run = Flow(name).latest_run
    failures = []
    if not run.successful:
        failures.append("latest run %s is not successful" % run.pathspec)

    class StepData(object):
        def __init__(self, step):
            self._task = step.task

        def __getattr__(self, item):
            return getattr(self._task.data, item)

    scope = {"run": run, "steps": {s.id for s in run}}
    for s in run:
        scope[s.id] = StepData(s)
    for expr in expects:
        try:
            ok = eval(expr, {"__builtins__": __builtins__}, dict(scope))
        except Exception as e:  # noqa: BLE001
            failures.append("%s -> raised %r" % (expr, e))
            continue
        if not ok:
            failures.append("%s -> False" % expr)
    print(json.dumps({"run": run.pathspec, "failures": failures}))
    return 1 if failures else 0


def verify_example(path, tmp, py, args):
    spec = parse_headers(path)
    base = os.path.basename(path)
    if spec["mode"] is None:
        return None
    if spec["mode"] == "pypi" and args.no_pypi:
        # Keep top-level options (e.g. --environment=pypi) but lint instead of run.
        top = spec["args"][: spec["args"].index("run")] if "run" in spec["args"] else spec["args"]
        spec["mode"], spec["args"] = "lint", top
    timeout = 1800 if spec["mode"] == "pypi" else 600

    if spec["mode"] == "run":
        cmd = [py, base, "run"] + spec["args"]
    elif spec["mode"] == "pypi":
        cmd = [py, base] + spec["args"]
    elif spec["mode"] == "lint":
        cmd = [py, base] + spec["args"] + ["show"]
    elif spec["mode"] == "pytest":
        cmd = [py, "-m", "pytest", base, "-q", "-p", "no:cacheprovider"]
    else:
        return (False, "unknown verify mode %r" % spec["mode"], 0)

    rc, out, dt = sh(cmd, tmp, timeout)
    if rc != 0:
        return (False, "`%s` exited %d\n%s" % (" ".join(cmd[1:]), rc, out[-3000:]), dt)
    for extra in spec["cmds"]:
        rc, out2, dt2 = sh([py, base] + extra, tmp, timeout)
        dt += dt2
        if rc != 0:
            return (False, "verify-cmd `%s` exited %d\n%s" % (" ".join(extra), rc, out2[-2000:]), dt)
    if spec["expects"] and spec["mode"] in ("run", "pypi"):
        name = flow_name(path)
        rc, out3, dt3 = sh(
            [py, os.path.abspath(__file__), "--_check", name, json.dumps(spec["expects"])],
            tmp,
            300,
        )
        dt += dt3
        if rc != 0:
            return (False, "expectations failed:\n%s" % out3[-3000:], dt)
    return (True, spec["mode"], dt)


PY_BLOCK_RE = re.compile(r"```python\n(.*?)```", re.S)
MAIN_RE = re.compile(r"^if __name__ == [\"']__main__[\"']:", re.M)


def verify_docs(skill_dir, tmp, py):
    """Lint (`show`) every complete flow embedded in the skill's markdown files."""
    results = []
    md_files = []
    for dirpath, _, files in os.walk(skill_dir):
        md_files += [os.path.join(dirpath, f) for f in files if f.endswith(".md")]
    for md in sorted(md_files):
        with open(md, encoding="utf-8") as f:
            text = f.read()
        for i, m in enumerate(PY_BLOCK_RE.finditer(text)):
            block = m.group(1)
            if not (FLOW_CLASS_RE.search(block) and MAIN_RE.search(block)):
                continue
            rel = os.path.relpath(md, skill_dir)
            # `<!-- verify-same-as: examples/x.py -->` before a block: the block must appear
            # verbatim in that (separately verified) example, e.g. when it needs data files.
            same = re.findall(r"<!--\s*verify-same-as:\s*(\S+)\s*-->", text[:m.start()])
            prev_block_end = text.rfind("```", 0, m.start() - 1)
            if same and text.rfind("verify-same-as", 0, m.start()) > prev_block_end:
                with open(os.path.join(skill_dir, same[-1]), encoding="utf-8") as f:
                    ok = block.strip() in f.read()
                results.append(("%s#block%d" % (rel, i), ok,
                                "identical to %s" % same[-1] if ok else
                                "block differs from %s" % same[-1], 0.0))
                continue
            fname = "doc_%s_%d.py" % (re.sub(r"\W", "_", rel), i)
            with open(os.path.join(tmp, fname), "w", encoding="utf-8") as f:
                f.write(block)
            rc, out, dt = sh([py, fname, "show"], tmp, 120)
            results.append(("%s#block%d" % (rel, i), rc == 0, out[-2000:] if rc else "lint", dt))
    return results


def _has_verify_script(folder):
    for f in os.listdir(folder):
        if f.endswith(".sh"):
            with open(os.path.join(folder, f), encoding="utf-8") as fh:
                if "# verify:" in fh.read():
                    return True
    return False


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--_check":
        sys.exit(check_expectations(sys.argv[2], json.loads(sys.argv[3])))

    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="skill name, e.g. metaflow-flows (D49)")
    ap.add_argument("--only", action="append", default=[], help="example file name(s)")
    ap.add_argument("--no-pypi", action="store_true", help="lint @pypi examples instead of running")
    ap.add_argument("--docs", action="store_true", help="also lint flows embedded in .md files")
    ap.add_argument("--keep", action="store_true", help="keep the temp dir")
    args = ap.parse_args()

    py = sys.executable
    args.skill_dir = os.path.join(ROOT, "skills", args.skill)
    if not os.path.isdir(args.skill_dir):
        sys.exit("unknown skill %r: %s not found" % (args.skill, args.skill_dir))
    examples_dir = os.path.join(args.skill_dir, "examples")
    tmp = tempfile.mkdtemp(prefix="verify-examples-")
    work = os.path.join(tmp, "examples")
    shutil.copytree(examples_dir, work)

    results = []
    for fname in sorted(os.listdir(work)):
        if not fname.endswith(".py") or (args.only and fname not in args.only):
            continue
        res = verify_example(os.path.join(work, fname), work, py, args)
        if res is None:
            continue
        ok, detail, dt = res
        results.append((fname, ok, detail, dt))
        print("%s  %-28s %6.1fs  %s" % ("PASS" if ok else "FAIL", fname, dt, detail if ok else ""))
        if not ok:
            print("      " + detail.replace("\n", "\n      "))

    # Deployment-skill example folders (deployments D16). Only folders holding a .sh with
    # `# verify:` headers are picked up, so flow-only skills behave exactly as before.
    dep_dirs = [d for d in sorted(os.listdir(work)) if os.path.isdir(os.path.join(work, d))
                and _has_verify_script(os.path.join(work, d))]
    VD = None
    if dep_dirs:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import verify_deployments as VD  # noqa: N812  (needs the outerbounds package)
        for d in dep_dirs:
            if args.only and d not in args.only:
                continue
            for name, ok, detail, dt in VD.verify_example_dir(os.path.join(work, d)):
                results.append((name, ok, detail, dt))
                print("%s  %-36s %6.1fs  %s" % ("PASS" if ok else "FAIL", name, dt, detail if ok else ""))
                if not ok:
                    print("      " + detail.replace("\n", "\n      "))

    if args.docs:
        docdir = os.path.join(tmp, "docs")
        os.makedirs(docdir)
        for name, ok, detail, dt in verify_docs(args.skill_dir, docdir, py):
            results.append((name, ok, detail, dt))
            print("%s  %-28s %6.1fs  %s" % ("PASS" if ok else "FAIL", name, dt, "lint" if ok else ""))
            if not ok:
                print("      " + detail.replace("\n", "\n      "))
        if VD is not None:
            for name, ok, detail, dt in VD.verify_docs(args.skill_dir):
                results.append((name, ok, detail, dt))
                print("%s  %-36s %6.1fs  %s" % ("PASS" if ok else "FAIL", name, dt, "" if ok else ""))
                if not ok:
                    print("      " + detail.replace("\n", "\n      "))

    failed = [r for r in results if not r[1]]
    print("\n%d checked, %d failed" % (len(results), len(failed)))
    if args.keep:
        print("temp dir:", tmp)
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
