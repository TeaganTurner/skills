"""Deployment-skill verification for scripts/verify_examples.py (deployments D16).

Imported by verify_examples.py only when an example *folder* contains a .sh file with
`# verify:` headers. Flow-only skills (metaflow-flows) never import this module, so their
verification is unchanged.

Run it with an interpreter that has the pinned `outerbounds` package installed, e.g.
    deployments/.venv/bin/python scripts/verify_examples.py --skill outerbounds-deployments --docs

Nothing here touches the network or real credentials (deployments D14). Configs and deploy
argv are validated in-process by the package's own code, with an empty METAFLOW_HOME and
the remote-config bypass set before import.

Headers, in the example's .sh file:
    # verify: config <file>               config validates (secrets stripped: their check needs network)
    # verify: deploy                      every `outerbounds app <sub>` line parses with the real CLI;
                                          deploy lines are merged with their --config-file and validated,
                                          plus the CLI-only pre-flight checks
    # verify: serve <port> <path>         build the real code package, extract it to a temp dir, run the
                                          merged `commands` there under `set -eEuo pipefail`, GET
                                          http://127.0.0.1:<port><path> -> 200, and require a wildcard bind
    # verify: no-serve <reason>           documents why the app isn't served locally
    # verify: client <file> [args]        run against a mock endpoint that requires x-api-key ({url} is
                                          replaced); must pass in env mode (METAFLOW_SERVICE_HEADERS, as
                                          in Kubernetes/Argo tasks) and config mode (config.json), and must
                                          exit non-zero without sending a request when there's no token
    # verify: flow <file> [args]          `python <file> [args]` (local metadata) against the mock, env mode
    # verify: api <dotted.path> [params]  attribute exists in the pinned package (and has these params)
    # expect: <python expr>               evaluated against the merged config (attribute or key access)
    # ships: <path> ...                   these files are in the code package
    # not-ships: <path> ...               these files are not
"""
import atexit
import http.server
import importlib
import inspect
import io
import json
import os
import re
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import threading
import time
import urllib.request

import yaml

TOKEN = "verify-token"
# Every temp file and dir this module makes lives under SCRATCH, removed at exit.
SCRATCH = tempfile.mkdtemp(prefix="verify-deployments-")
atexit.register(shutil.rmtree, SCRATCH, True)
EMPTY_HOME = tempfile.mkdtemp(prefix="mfhome-", dir=SCRATCH)
CONFIG_HOME = tempfile.mkdtemp(prefix="mfhome-cfg-", dir=SCRATCH)
with open(os.path.join(CONFIG_HOME, "config.json"), "w") as _f:
    json.dump({"METAFLOW_SERVICE_AUTH_KEY": TOKEN}, _f)

_SCRUB = ("METAFLOW_PROFILE", "OBP_CONFIG_DIR", "METAFLOW_SERVICE_HEADERS",
          "METAFLOW_SERVICE_AUTH_KEY", "METAFLOW_SERVICE_URL")
_INPROC = {"METAFLOW_HOME": EMPTY_HOME, "__REMOTE_CONFIG_HAS_BEEN_RESOLVED__": "{}",
           "APPS_CLI_LOADING_IN_OUTERBOUNDS": "true"}
for _k in _SCRUB:
    os.environ.pop(_k, None)
os.environ.update(_INPROC)  # must precede any metaflow / outerbounds import

# `from outerbounds.apps import cli` returns the click group defined in apps/__init__.py,
# not the module, so import the module by path.
OBCLI = importlib.import_module("outerbounds.apps.cli")  # noqa: E402
from metaflow_extensions.outerbounds.plugins.apps.core import app_config as _ac  # noqa: E402
from metaflow_extensions.outerbounds.plugins.apps.core.code_package.code_packager import (  # noqa: E402
    DEFAULT_FILE_SUFFIXES, CodePackager)

AppConfig = _ac.AppConfig
SCHEMA_PATH = os.path.join(os.path.dirname(_ac.__file__), "config_schema.yaml")
SUBCOMMANDS = {n: getattr(OBCLI, n) for n in ("deploy", "list", "delete", "suspend", "resume", "info", "logs")}
VENV_BIN = os.path.dirname(sys.executable)


# --------------------------------------------------------------------------- helpers

class AttrDict(dict):
    """dict with attribute access, for `# expect:` expressions."""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)


def _attr(x):
    if isinstance(x, dict):
        return AttrDict({k: _attr(v) for k, v in x.items()})
    if isinstance(x, list):
        return [_attr(v) for v in x]
    return x


def _schema_keys():
    """Allowed keys per level, from the package's config_schema.yaml."""
    with open(SCHEMA_PATH) as f:
        schema = yaml.safe_load(f)

    def walk(node):
        props = node.get("properties") or {}
        return {k: walk(v) if isinstance(v, dict) and v.get("properties") else None for k, v in props.items()}

    return walk(schema)


SCHEMA_KEYS = _schema_keys()


def unknown_keys(data, allowed=SCHEMA_KEYS, prefix=""):
    """The platform silently ignores unknown keys (config_utils.py:934), so we flag them."""
    bad = []
    if not isinstance(data, dict):
        return bad
    for k, v in data.items():
        if k not in allowed:
            bad.append(prefix + k)
        elif allowed[k] and isinstance(v, dict):
            bad += unknown_keys(v, allowed[k], prefix + k + ".")
    return bad


def _sub_env(home, extra=None):
    env = {k: v for k, v in os.environ.items() if k not in _INPROC and k not in _SCRUB}
    env.update({"METAFLOW_HOME": home, "PATH": VENV_BIN + os.pathsep + env.get("PATH", ""),
                "PYTHONDONTWRITEBYTECODE": "1"})
    env.update(extra or {})
    return env


class _chdir:
    def __init__(self, d):
        self.d, self.old = d, None

    def __enter__(self):
        self.old = os.getcwd()
        os.chdir(self.d)

    def __exit__(self, *a):
        os.chdir(self.old)


def _short(e, limit=90):
    """Short form of a package error: first part only, wrapper text dropped (deployments D21)."""
    msg = str(e).split("\n\tThis configuration is set via")[0]
    msg = " ".join(msg.replace("The configuration is invalid.", "").replace("Exception:", "").split())
    return msg if len(msg) <= limit else msg[:limit - 1] + "…"


# --------------------------------------------------------------------------- config

def _load_without_secrets(path):
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    secrets = data.pop("secrets", None)
    tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, dir=SCRATCH)
    yaml.safe_dump(data, tmp)
    tmp.close()
    return data, secrets, tmp.name


def validate_config_file(path, cwd):
    """Returns (merged_dict, errors)."""
    with _chdir(cwd):
        data, secrets, tmp = _load_without_secrets(path)
        errs = ["unknown key (silently ignored by the platform): " + k for k in unknown_keys(data)]
        try:
            cfg = AppConfig.from_file(tmp)
            cfg.commit()
            d = cfg.to_dict()
            d["secrets"] = secrets
            return d, errs
        except Exception as e:  # noqa: BLE001
            return None, errs + ["%s: %s" % (type(e).__name__, _short(e))]


def cli_only_checks(d):
    """Pre-flight checks that live in the CLI, not in AppConfig.commit()."""
    errs, un = [], "__unassigned__"
    if d.get("skip_code_package") and not d.get("no_deps"):
        errs.append("--skip-code-package requires --no-deps (outerbounds/apps/cli.py:475-480)")
    if not d.get("commands") and not d.get("no_deps"):
        errs.append("No command provided: give one after `--` or in `commands:` (outerbounds/apps/cli.py:482-488)")
    p, b = d.get("project"), d.get("branch")
    if (p not in (None, un)) != (b not in (None, un)):
        errs.append("--project and --branch must be set together (outerbounds/apps/cli.py:651-660)")
    return errs


def build_deploy(argv, cwd, stub_config=False):
    """Parse `outerbounds app deploy <argv>` with the real click command (never invoked),
    then merge and validate exactly as cli.py:453-468 does. Returns (dict, errors)."""
    with _chdir(cwd):
        try:
            ctx = SUBCOMMANDS["deploy"].make_context("deploy", list(argv))
        except Exception as e:  # noqa: BLE001  (click usage errors)
            return None, ["argv: %s: %s" % (type(e).__name__, e)]
        opts = dict(ctx.params)
        opts["commands"] = OBCLI.parse_cli_commands(opts.pop("command", ()) or ())
        cli_secrets = list(opts.get("secrets") or [])
        opts["secrets"] = None
        cfg_file = opts.pop("config_file", None)
        errs, file_secrets = [], None
        try:
            if cfg_file and stub_config:
                tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, dir=SCRATCH)
                yaml.safe_dump({"name": "doc-stub", "port": 8000}, tmp)
                tmp.close()
                cfg = AppConfig.from_file(tmp.name)
                cfg.update_from_cli_options(opts)
            elif cfg_file:
                data, file_secrets, tmp = _load_without_secrets(cfg_file)
                errs += ["unknown key (silently ignored by the platform): " + k for k in unknown_keys(data)]
                cfg = AppConfig.from_file(tmp)
                cfg.update_from_cli_options(opts)
            else:
                cfg = AppConfig.from_cli(opts)
            cfg.commit()
        except Exception as e:  # noqa: BLE001
            return None, errs + ["%s: %s" % (type(e).__name__, _short(e))]
        d = cfg.to_dict()
        d["secrets"] = (file_secrets or []) + cli_secrets or None
        checks = cli_only_checks(d)
        if cfg_file and stub_config:  # stub has no commands; the real file would
            checks = [c for c in checks if not c.startswith("No command")]
        return d, errs + checks


def parse_subcommand(sub, argv):
    if sub not in SUBCOMMANDS:
        return ["unknown subcommand `outerbounds app %s`" % sub]
    try:
        SUBCOMMANDS[sub].make_context(sub, list(argv))
        return []
    except Exception as e:  # noqa: BLE001
        return ["%s: %s" % (type(e).__name__, e)]


def shell_app_commands(text):
    """`outerbounds app <sub> ...` invocations in shell text -> [(sub, argv)]."""
    text = re.sub(r"\\\n", " ", text)
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("$ "):
            s = s[2:]
        if s.startswith("outerbounds app "):
            toks = shlex.split(s, comments=True)
            out.append((toks[2], toks[3:]))
    return out


# --------------------------------------------------------------------------- package / serve

def package_files(d, cwd):
    """Exact members of the code package `app deploy` would upload (cli.py:507-514, 307-342)."""
    if d.get("skip_code_package"):
        return None, []
    pkg = d.get("package") or {}
    with _chdir(cwd):
        blob = CodePackager.default_package_create(
            pkg.get("src_paths") or [cwd], pkg.get("suffixes") or DEFAULT_FILE_SUFFIXES, {})
    with tarfile.open(fileobj=io.BytesIO(blob)) as t:
        names = sorted(m.name for m in t.getmembers() if m.isfile() and not m.name.startswith("INFO"))
    return blob, names


def marshal_env(environment):
    """As capsule.py:250-268: dict/list -> JSON, everything else -> str()."""
    out = {}
    for k, v in (environment or {}).items():
        out[k] = json.dumps(v) if isinstance(v, (dict, list)) else str(v)
    return out


def _port_free(port, wait=20):
    """Free for a new listener (SO_REUSEADDR, so TIME_WAIT from the previous example's
    server doesn't count). Waits briefly for a just-stopped server to release it."""
    deadline = time.time() + wait
    while True:
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("0.0.0.0", port))
                return True
            except OSError:
                if time.time() > deadline:
                    return False
        time.sleep(0.5)


def _wildcard_listen(port):
    p = subprocess.run(["lsof", "-nP", "-iTCP:%d" % port, "-sTCP:LISTEN"], capture_output=True, text=True)
    lines = p.stdout.splitlines()[1:]
    wild = any(("*:%d" % port) in l or ("0.0.0.0:%d" % port) in l or ("[::]:%d" % port) in l for l in lines)
    return wild, " | ".join(l.split()[-2] for l in lines if l.split())


def serve(d, cwd, port, path, timeout=120):
    if d.get("port") != port:
        return False, "config port %s != serve port %s" % (d.get("port"), port)
    if not d.get("commands"):
        return False, "no commands to run"
    if not _port_free(port):
        return False, "port %d busy on this machine" % port
    blob, _ = package_files(d, cwd)
    run_dir = tempfile.mkdtemp(prefix="serve-", dir=SCRATCH)
    if blob:
        with tarfile.open(fileobj=io.BytesIO(blob)) as t:
            t.extractall(run_dir, filter="data")
    script = "set -eEuo pipefail\n" + "\n".join(d["commands"])
    log = open(os.path.join(run_dir, "_serve.log"), "w+")
    proc = subprocess.Popen(["bash", "-c", script], cwd=run_dir,
                            env=_sub_env(EMPTY_HOME, marshal_env(d.get("environment"))),
                            stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    url = "http://127.0.0.1:%d%s" % (port, path)
    t0, ok, why = time.time(), False, "timed out after %ds" % timeout
    try:
        while time.time() - t0 < timeout:
            if proc.poll() is not None:
                why = "process exited %d before serving" % proc.returncode
                break
            try:
                with urllib.request.urlopen(url, timeout=2) as r:
                    if r.status == 200:
                        ok = True
                        break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.5)
        if ok:
            wild, where = _wildcard_listen(port)
            if not wild:
                ok, why = False, "listening on %s, not all interfaces (bind 0.0.0.0)" % where
            else:
                why = "GET %s -> 200 in %.1fs; bound %s" % (path, time.time() - t0, where)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
            proc.wait(10)
        except Exception:  # noqa: BLE001
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except Exception:  # noqa: BLE001
                pass
    if not ok:
        log.seek(0)
        why += "\n" + log.read()[-2000:]
    shutil.rmtree(run_dir, ignore_errors=True)
    return ok, why


# --------------------------------------------------------------------------- mock endpoint

class MockEndpoint:
    """Local HTTP server that requires `x-api-key: verify-token` and records requests."""

    def __init__(self):
        self.requests = []
        owner = self

        class H(http.server.BaseHTTPRequestHandler):
            def _handle(self):
                n = int(self.headers.get("Content-Length") or 0)
                if n:
                    self.rfile.read(n)
                key = self.headers.get("x-api-key")
                owner.requests.append((self.command, self.path, key))
                ok = key == TOKEN
                body = json.dumps({"ok": True, "label": "positive", "score": 0.5, "data": [{"id": "mock"}],
                                   "choices": [{"message": {"role": "assistant", "content": "hello"}}]}
                                  if ok else {"error": "missing or wrong x-api-key"}).encode()
                self.send_response(200 if ok else 401)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            do_GET = do_POST = _handle

            def log_message(self, *a):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]

    def __enter__(self):
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *a):
        self.server.shutdown()


def _run_with_mock(cmd_tokens, cwd, home, extra_env, timeout=180):
    with MockEndpoint() as mock:
        cmd = [sys.executable] + [t.replace("{url}", mock.url) for t in cmd_tokens]
        p = subprocess.run(cmd, cwd=cwd, env=_sub_env(home, extra_env), capture_output=True,
                           text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr)[-1500:], list(mock.requests)


def check_client(tokens, cwd):
    modes = [("env", EMPTY_HOME, {"METAFLOW_SERVICE_HEADERS": json.dumps({"x-api-key": TOKEN})}),
             ("config", CONFIG_HOME, {})]
    notes = []
    for mode, home, extra in modes:
        rc, out, reqs = _run_with_mock(tokens, cwd, home, extra)
        if rc != 0 or not reqs or any(k != TOKEN for _, _, k in reqs):
            return False, "%s mode: rc=%d requests=%s\n%s" % (mode, rc, reqs, out)
        notes.append("%s:%s" % (mode, ",".join("%s %s" % (m, p) for m, p, _ in reqs)))
    rc, out, reqs = _run_with_mock(tokens, cwd, EMPTY_HOME, {})
    if rc == 0 or any(k != TOKEN for _, _, k in reqs):
        return False, "no-token mode should fail before sending: rc=%d requests=%s" % (rc, reqs)
    notes.append("no-token: exits %d, sends nothing" % rc)
    return True, "; ".join(notes)


def check_flow(tokens, cwd):
    work = tempfile.mkdtemp(prefix="flow-", dir=SCRATCH)
    for f in os.listdir(cwd):
        if f.endswith(".py"):
            shutil.copy(os.path.join(cwd, f), work)
    extra = {"METAFLOW_SERVICE_HEADERS": json.dumps({"x-api-key": TOKEN}), "METAFLOW_USER": "verifier",
             "USERNAME": "verifier", "METAFLOW_DEFAULT_METADATA": "local", "METAFLOW_DEFAULT_DATASTORE": "local"}
    rc, out, reqs = _run_with_mock(tokens, work, EMPTY_HOME, extra, timeout=300)
    shutil.rmtree(work, ignore_errors=True)
    if rc != 0 or not reqs or any(k != TOKEN for _, _, k in reqs):
        return False, "rc=%d requests=%s\n%s" % (rc, reqs, out)
    return True, "flow ran locally (env-mode headers); requests: %s" % [(m, p) for m, p, _ in reqs]


def check_api(dotted, params):
    parts = dotted.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
            rest = parts[i:]
            break
        except ImportError:
            continue
    else:
        return False, "cannot import %s" % dotted
    try:
        for p in rest:
            obj = inspect.getattr_static(obj, p) if p == rest[-1] else getattr(obj, p)
    except AttributeError:
        return False, "%s not found" % dotted
    fn = getattr(obj, "__func__", obj)
    if params:
        if not callable(fn):
            return False, "%s is not callable" % dotted
        names = set(inspect.signature(fn).parameters)
        missing = [p for p in params if p not in names]
        if missing:
            return False, "%s lacks params %s" % (dotted, missing)
    return True, "%s (%s)" % (dotted, type(obj).__name__)


# --------------------------------------------------------------------------- examples

def _headers(path):
    spec = {"verify": [], "expect": [], "ships": [], "not_ships": []}
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            for tag, key in (("# verify:", "verify"), ("# expect:", "expect"),
                             ("# ships:", "ships"), ("# not-ships:", "not_ships")):
                if line.startswith(tag):
                    val = line[len(tag):].strip()
                    if key in ("ships", "not_ships"):
                        spec[key] += val.split()
                    elif key == "verify":
                        spec[key].append(shlex.split(val))
                    else:
                        spec[key].append(val)
    return spec


def entry_script(folder):
    for f in sorted(os.listdir(folder)):
        if f.endswith(".sh"):
            with open(os.path.join(folder, f)) as fh:
                if "# verify:" in fh.read():
                    return os.path.join(folder, f)
    return None


def verify_example_dir(folder):
    """Returns [(name, ok, detail, seconds)]."""
    name = os.path.basename(folder)
    script = entry_script(folder)
    spec = _headers(script)
    with open(script) as f:
        app_cmds = shell_app_commands(f.read())
    results, merged = [], None

    def add(check, ok, detail, t0):
        results.append(("%s:%s" % (name, check), ok, detail, time.time() - t0))

    for v in spec["verify"]:
        mode, args, t0 = v[0], v[1:], time.time()
        if mode == "config":
            d, errs = validate_config_file(args[0], folder)
            merged = merged or d
            add("config", not errs, "; ".join(errs) or "%s valid" % args[0], t0)
        elif mode == "deploy":
            if not app_cmds:
                add("deploy", False, "no `outerbounds app` line in %s" % os.path.basename(script), t0)
            for sub, argv in app_cmds:
                if sub == "deploy":
                    d, errs = build_deploy(argv, folder)
                    if d is not None:
                        merged = d
                    add("deploy", not errs, "; ".join(errs) or "argv parsed, merged and valid", t0)
                else:
                    errs = parse_subcommand(sub, argv)
                    add("app-" + sub, not errs, "; ".join(errs) or "argv parsed", t0)
        elif mode == "serve":
            if merged is None:
                add("serve", False, "no valid config to serve", t0)
            else:
                ok, why = serve(merged, folder, int(args[0]), args[1] if len(args) > 1 else "/")
                add("serve", ok, why, t0)
        elif mode == "no-serve":
            add("serve", True, "skipped: " + " ".join(args), t0)
        elif mode == "client":
            ok, why = check_client(args, folder)
            add("client " + args[0], ok, why, t0)
        elif mode == "flow":
            ok, why = check_flow(args, folder)
            add("flow " + args[0], ok, why, t0)
        elif mode == "api":
            ok, why = check_api(args[0], args[1:])
            add("api", ok, why, t0)
        else:
            add(mode, False, "unknown verify mode", t0)

    t0 = time.time()
    if merged is not None:
        scope = dict(_attr(merged))
        fails = []
        for expr in spec["expect"]:
            try:
                if not eval(expr, {"__builtins__": __builtins__}, scope):
                    fails.append(expr + " -> False")
            except Exception as e:  # noqa: BLE001
                fails.append("%s -> raised %r" % (expr, e))
        if spec["expect"]:
            add("expect", not fails, "; ".join(fails) or "%d expectations hold" % len(spec["expect"]), t0)
        _, files = package_files(merged, folder)
        missing = [f for f in spec["ships"] if f not in files]
        extra = [f for f in spec["not_ships"] if f in files]
        ok = not missing and not extra
        detail = "ships: " + (" ".join(files) if files else "(no code package)")
        if missing:
            detail += "; MISSING " + " ".join(missing)
        if extra:
            detail += "; UNEXPECTED " + " ".join(extra)
        add("package", ok, detail, t0)
    elif spec["expect"] or spec["ships"]:
        add("expect", False, "no valid config to check expectations against", t0)
    return results


# --------------------------------------------------------------------------- docs

def _same_as(src, raw, body):
    """Verbatim match: the raw block (e.g. an indented method excerpt) or its dedented form."""
    return raw.strip() in src or body.strip() in src


FENCE_RE = re.compile(r"```(\w*)\n(.*?)```", re.S)
MARK_RE = re.compile(r"<!--\s*verify:\s*([\w-]+)[^>]*-->")
SAME_RE = re.compile(r"<!--\s*verify-same-as:\s*(\S+)\s*-->")


def verify_docs(skill_dir):
    """Check every config, CLI and python snippet in the skill's markdown.

    yaml with top-level keys -> merged into {name, port} if needed, unknown keys flagged, validated
    bash/sh/shell          -> each `outerbounds app` line parsed; deploy lines merged and validated
    python                 -> compiled; with <!-- verify-same-as: path --> must appear verbatim there
    <!-- verify: expect-fail --> before a block: the block must FAIL (deliberate wrong example)
    <!-- verify: skip ... -->     before a block: not checked (reason in the comment)
    """
    results = []
    md_files = sorted(os.path.join(dp, f) for dp, _, fs in os.walk(skill_dir) for f in fs if f.endswith(".md"))
    for md in md_files:
        rel = os.path.relpath(md, skill_dir)
        text = open(md).read()
        prev_end = 0
        for i, m in enumerate(FENCE_RE.finditer(text)):
            # Blocks inside markdown list items carry the list indentation.
            raw = m.group(2)
            lang, body, t0 = m.group(1).lower(), textwrap.dedent(raw), time.time()
            between = text[prev_end:m.start()]
            prev_end = m.end()
            marks = MARK_RE.findall(between)
            mark = marks[-1] if marks else None
            if mark == "skip":
                continue
            errs, checked = [], None
            same = SAME_RE.findall(between)
            if same and lang != "python":  # verbatim copy of an example file, then checked as usual
                with open(os.path.join(skill_dir, same[-1])) as f:
                    if not _same_as(f.read(), raw, body):
                        errs.append("block differs from %s" % same[-1])
            if lang in ("yaml", "yml"):
                try:
                    data = yaml.safe_load(body)
                except yaml.YAMLError as e:
                    data = None
                    errs.append("yaml: %s" % e)
                    checked = "config"
                if isinstance(data, dict):
                    checked = "config"
                    full = dict({"name": "doc-stub", "port": 8000}, **data)
                    tmp = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, dir=SCRATCH)
                    yaml.safe_dump(full, tmp)
                    tmp.close()
                    # src_paths in snippets are illustrative; validate them relative to nothing
                    if isinstance(full.get("package"), dict):
                        full["package"].pop("src_paths", None)
                        with open(tmp.name, "w") as f:
                            yaml.safe_dump(full, f)
                    errs += validate_config_file(tmp.name, tempfile.gettempdir())[1]
            elif lang in ("bash", "sh", "shell", "console"):
                cmds = shell_app_commands(body)
                if cmds:
                    checked = "cli"
                for sub, argv in cmds:
                    if sub == "deploy":
                        _, e = build_deploy(argv, tempfile.gettempdir(), stub_config=True)
                    else:
                        e = parse_subcommand(sub, argv)
                    errs += ["`outerbounds app %s %s`: %s" % (sub, " ".join(argv), x) for x in e]
            elif lang == "python":
                same = SAME_RE.findall(between)
                if same:
                    checked = "same-as"
                    with open(os.path.join(skill_dir, same[-1])) as f:
                        if not _same_as(f.read(), raw, body):
                            errs = ["block differs from %s" % same[-1]]
                else:
                    checked = "python"
                    try:
                        compile(body, "%s#block%d" % (rel, i), "exec")
                    except SyntaxError as e:
                        errs = ["syntax: %s" % e]
            if checked is None:
                continue
            label = "%s#block%d(%s)" % (rel, i, checked)
            if mark == "expect-fail":
                results.append((label + " expect-fail", bool(errs),
                                "fails as intended: " + "; ".join(errs) if errs else "expected a failure, got none",
                                time.time() - t0))
            else:
                results.append((label, not errs, "; ".join(errs) or "ok", time.time() - t0))
    # SKILL.md frontmatter name must match the folder (Agent Skills format)
    with open(os.path.join(skill_dir, "SKILL.md")) as f:
        head = f.read().split("---")[1]
    fm = yaml.safe_load(head)
    want = os.path.basename(os.path.normpath(skill_dir))
    results.append(("SKILL.md frontmatter", fm.get("name") == want and bool(fm.get("description")),
                    "name=%r description=%d chars" % (fm.get("name"), len(fm.get("description") or "")), 0.0))
    return results
