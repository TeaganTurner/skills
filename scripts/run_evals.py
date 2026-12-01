#!/usr/bin/env python
"""Launch eval runs for a skill with the Kilo CLI: each prompt x {skill, baseline} in a
fresh temp dir.

SAFE BY DEFAULT: without --execute this only prints what it would do (no kilo sessions,
no temp dirs). Launching requires --execute AND --account <email>, and the email must
match the account `kilo profile` reports. Each run is a headless `kilo run` session whose
model usage is billed to that Kilo account's balance (Kilo Gateway).

Per run:
  1. mkdir  $EVAL_ROOT/<round>/<prompt_id>/<variant>-<rep>/   (outside the repo)
  2. copy   <skill>/evals/fixtures/<prompt_id>/*  (except _-prefixed dirs)
  3. skill variant only: copy skills/<skill>/ -> <run>/.kilo/skills/<skill>/
  4. run    `setup` commands (repo .venv python on PATH)
  5. launch `kilo run` (see build_command / run_env), capture the JSON event stream
  6. write  meta.json (command, account, skill hash, exit code, duration, trigger)

Isolation (identical for both variants):
  - Run dirs and the agents' Python env live in $TMPDIR/mf-skill-sandbox (outside the repo);
    metaflow there is the PyPI wheel, not the repo's editable clone. Inherited env vars that
    mention the repo are dropped.
  - XDG_CONFIG_HOME -> an empty dir, so ~/.config/kilo/kilo.jsonc (your personal
    permissions etc.) is NOT loaded. Auth still comes from ~/.local/share/kilo/auth.json.
  - KILO_CONFIG_CONTENT -> EVAL_PERMISSIONS below (bash deny-list: installs, network, repo
    and credential paths; no web, no memory, file tools limited to the run dir).
  - `--pure` (no external plugins such as codebase indexing), `--auto` to approve anything
    not explicitly denied (no interactive prompts can hang a headless run).

Usage:
  $SBPY scripts/run_evals.py --skill metaflow-flows                    # dry run: print plan
  $SBPY scripts/run_evals.py --skill metaflow-flows --prepare-only --only foreach-files
  $SBPY scripts/run_evals.py --skill metaflow-flows --execute --account you@example.com --round R
($SBPY = the sandbox venv python, $TMPDIR/mf-skill-sandbox/venv/bin/python)
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import concurrent.futures

from metaflow._vendor import yaml  # vendored PyYAML: no extra dependency

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
# Isolated sandbox (decisions.md D33): run dirs AND the Python env the agents use live
# outside the repo. The sandbox venv has metaflow from PyPI (not the editable
# <skill>/sources/metaflow clone), so nothing an agent runs points back into the repo. The name
# deliberately doesn't contain "ob-skills", which the bash deny-list blocks.
SANDBOX = os.path.join(tempfile.gettempdir(), "mf-skill-sandbox")
EVAL_VENV = os.environ.get("EVAL_VENV") or os.path.join(SANDBOX, "venv")
VENV_BIN = os.path.join(EVAL_VENV, "bin")
DEFAULT_EVAL_ROOT = os.path.join(SANDBOX, "runs")
LEGACY_EVAL_ROOT = os.path.join(tempfile.gettempdir(), "ob-skills-evals")  # round 1


def skill_paths(skill):
    """Repo layout (D49): published skill in skills/<skill>/; everything used to build and
    evaluate it in <skill>/ (plan.md, research/, evals/). Shared by all scripts."""
    project = os.path.join(ROOT, skill)
    evals = os.path.join(project, "evals")
    return {"skill": os.path.join(ROOT, "skills", skill), "project": project, "evals": evals,
            "results": os.path.join(evals, "results"), "research": os.path.join(project, "research")}


APP_KILO = "/Applications/Kilo.app/Contents/Resources/kilo/darwin-arm64/bin/kilo"
DEFAULT_MODEL = "kilo/anthropic/claude-sonnet-5.5"

# Permissions for every eval session (both variants). Within an object the LAST matching
# rule wins, so the broad allow comes first and denies follow.
#
# bash is a DENY-LIST since D32/D33: the earlier allow-list made Kilo report `bash "*"
# deny` for any unlisted command (cat, then sed), and agents concluded ALL bash was
# blocked (two round-1 eval bugs). Denied for both variants:
#   - package installs and network tools (protect the shared venv; no web lookups)
#   - anything referencing the repo/your code dir, Kilo/Claude config and credentials,
#     SSH keys (isolation from "base data" and secrets)
#   - privilege escalation and filesystem-wide searches
# Read/edit/glob/grep TOOLS are confined to the run dir by external_directory: deny.
DENY_BASH = [
    # installs / network
    "pip *", "pip3 *", "*-m pip *", "*-m pip", "uv *", "uvx *", "conda *", "mamba *",
    "micromamba *", "brew *", "npm *", "npx *", "curl *", "wget *", "git *", "gh *",
    "ssh *", "scp *", "rsync *", "nc *",
    # privilege / system-wide
    "sudo *", "su *", "find / *", "find ~*", "rm -rf /*", "rm -rf ~*",
    # base data and secrets
    "*%s/code*" % HOME, "*~/code*", "*$HOME/code*", "*ob-skills*",
    "*/.config/kilo*", "*/.local/share/kilo*", "*/.claude*", "*/.ssh*", "*auth.json*",
    "*/Library/Application Support/Kilo*", "*.metaflowconfig*",
]
EVAL_PERMISSIONS = {
    "permission": {
        "read": "allow",
        "edit": "allow",
        "glob": "allow",
        "grep": "allow",
        "list": "allow",
        "skill": "allow",
        "todowrite": "allow",
        "todoread": "allow",
        "bash": dict([("*", "allow")] + [(p, "deny") for p in DENY_BASH]),
        "external_directory": "deny",
        "webfetch": "deny",
        "websearch": "deny",
        "codesearch": "deny",
        "semantic_search": "deny",
        "kilo_memory_save": "deny",
        "kilo_memory_recall": "deny",
        "question": "deny",
    }
}


# Diagnostic variant (D41): skill installed AND the prompt tells the agent to use it, to
# separate the skill's content from whether the model loads it. Prepended at launch time;
# prompt files are never edited. The judge always sees the ORIGINAL prompt text.
DIAGNOSTIC_PREAMBLE_TEMPLATE = ("Use the {skill} skill for this task: load it and follow it "
                                "before writing any code.")
DIAGNOSTIC_PREAMBLE = DIAGNOSTIC_PREAMBLE_TEMPLATE.format(skill="metaflow-flows")  # set in main()
SKILL_VARIANTS = ("skill", "diagnostic")


def kilo_bin():
    return os.environ.get("KILO_BIN") or shutil.which("kilo") or APP_KILO


def build_command(prompt_text, model, run_dir, title):
    return [
        kilo_bin(), "run",
        "--pure",
        "--auto",
        "--format", "json",
        "--model", model,
        "--agent", "code",
        "--dir", run_dir,
        "--title", title,
        prompt_text,
    ]


def session_permissions(run_dir):
    """EVAL_PERMISSIONS plus per-session isolation from sibling runs (D39).

    The leakage audit (D37) found bash can reach paths under $TMPDIR outside the run dir
    (external_directory doesn't block them), so with parallel sessions a baseline could
    in principle read a sibling skill run's .kilo/skills copy. Deny every path under the
    sandbox runs root, then re-allow this session's own run dir (last match wins). Both
    /var and /private/var spellings are covered. Relative escapes (`cat ../../x`) aren't
    caught by string patterns; scripts/audit_leakage.py detects those after each round."""
    perms = json.loads(json.dumps(EVAL_PERMISSIONS))
    bash = perms["permission"]["bash"]
    roots = {DEFAULT_EVAL_ROOT, LEGACY_EVAL_ROOT}
    for r in list(roots):
        roots.add("/private" + r if not r.startswith("/private") else r[len("/private"):])
    own = {run_dir, "/private" + run_dir if not run_dir.startswith("/private") else run_dir[len("/private"):]}
    for r in sorted(roots):
        bash["*%s/*" % r] = "deny"
    for d in sorted(own):
        bash["*%s*" % d] = "allow"
    # D45: Kilo checks external_directory lexically against --dir. On macOS $TMPDIR has two
    # spellings (/var/... and its realpath /private/var/...); `pwd` returns the latter, so a
    # session using its own absolute path was denied. Allow both spellings of the own run
    # dir only; everything else outside it stays denied.
    perms["permission"]["external_directory"] = dict(
        [("*", "deny")] + [(os.path.join(d, "*"), "allow") for d in sorted(own)] +
        [(d, "allow") for d in sorted(own)])
    return perms


def run_env(xdg_dir=None, run_dir=None):
    # Drop any inherited variable that mentions the repo (e.g. OLDPWD, a repo venv).
    env = {k: v for k, v in os.environ.items() if ROOT not in v and k not in ("OLDPWD", "PWD")}
    env["PATH"] = os.pathsep.join([VENV_BIN] + [p for p in env.get("PATH", "").split(os.pathsep)
                                                if p and ROOT not in p])
    env["VIRTUAL_ENV"] = EVAL_VENV
    env["METAFLOW_USER"] = "evaluser"
    env["PIP_NO_INDEX"] = "1"  # belt and braces: pip can't download into the shared venv
    env.pop("PYTHONPATH", None)
    if xdg_dir:
        env["XDG_CONFIG_HOME"] = xdg_dir
        env["KILO_CONFIG_CONTENT"] = json.dumps(
            session_permissions(run_dir) if run_dir else EVAL_PERMISSIONS)
        env["KILO_DISABLE_SKILL_SHELL"] = "1"
        for k in ("KILO_CONFIG", "KILO_CONFIG_DIR", "KILO_DISABLE_PROJECT_CONFIG"):
            env.pop(k, None)
    return env


def account_status():
    """Parse `kilo profile` (Name/Email/Team/Balance lines) and `kilo auth list`."""
    info = {"loggedIn": False}
    out = subprocess.run([kilo_bin(), "profile"], capture_output=True, text=True)
    for line in out.stdout.splitlines():
        m = re.match(r"\s*(Name|Email|Team|Balance):\s*(.+)", line)
        if m:
            info[m.group(1).lower()] = m.group(2).strip()
    info["loggedIn"] = "email" in info
    auth = subprocess.run([kilo_bin(), "auth", "list"], capture_output=True, text=True)
    info["credentials"] = re.sub(r"\x1b\[[0-9;]*m", "", auth.stdout).strip()
    return info


# OS/cache junk is never part of a skill (D49: a Finder .DS_Store changed the hash and was
# copied into 9 refine2 run dirs; no agent read it). Excluded from hashing and copying.
SKILL_JUNK = (".DS_Store", "__pycache__", ".metaflow", ".metaflow_spin", ".pytest_cache")


def _is_junk(name):
    return name in SKILL_JUNK or name.endswith(".pyc")


def skill_hash(skill_dir):
    h = hashlib.sha256()
    for dirpath, dirnames, files in sorted(os.walk(skill_dir)):
        dirnames[:] = sorted(d for d in dirnames if not _is_junk(d))
        for f in sorted(x for x in files if not _is_junk(x)):
            p = os.path.join(dirpath, f)
            h.update(os.path.relpath(p, skill_dir).encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
    return h.hexdigest()[:12]


def full_prompt(p, variant=None):
    text = p["prompt"].strip()
    if variant == "diagnostic":
        text = DIAGNOSTIC_PREAMBLE + "\n\n" + text
    if p.get("env"):
        text += "\n\n" + p["env"].strip()
    return text


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def session_usage(transcript_path):
    """Sum cost (USD) and tokens over Kilo `step_finish` events."""
    cost, tokens = 0.0, 0
    if os.path.exists(transcript_path):
        with open(transcript_path, encoding="utf-8") as f:
            for line in f:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") == "step_finish":
                    part = ev.get("part", {})
                    cost += float(part.get("cost") or 0)
                    tokens += int((part.get("tokens") or {}).get("total") or 0)
    return round(cost, 6), tokens


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def detect_trigger(transcript_path, skill_name):
    """True if the session called the `skill` tool for this skill, or read its SKILL.md.

    The Kilo JSON event schema isn't pinned here, so this scans every object in every
    event for a tool-call-like dict (a "tool"/"name" field) and checks its contents.
    Verified against a real transcript in the smoke run before round 1.
    """
    if not os.path.exists(transcript_path):
        return None
    with open(transcript_path, encoding="utf-8") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            for d in _walk(ev):
                tool = d.get("tool") or d.get("name")
                if not isinstance(tool, str):
                    continue
                blob = json.dumps(d.get("input", d.get("state", d)))
                if tool == "skill" and skill_name in blob:
                    return True
                # Any tool touching a file inside the installed skill counts (D35): agents
                # (notably Haiku) read references/ or examples/ directly without SKILL.md.
                if tool in ("read", "glob", "grep", "list", "bash") and \
                        ("skills/%s" % skill_name) in blob:
                    return True
    return False


def prepare(run_dir, p, variant, skill, fixtures_dir, skill_dir):
    os.makedirs(run_dir)
    fx = os.path.join(fixtures_dir, p["id"])
    if os.path.isdir(fx):
        for name in os.listdir(fx):
            if name.startswith("_"):  # _grader/, _golden/, _trap/ are never shown to agents
                continue
            src = os.path.join(fx, name)
            dst = os.path.join(run_dir, name)
            (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
    if variant in SKILL_VARIANTS:
        shutil.copytree(skill_dir, os.path.join(run_dir, ".kilo", "skills", skill),
                        ignore=lambda _d, names: [n for n in names if _is_junk(n)])
    for item in p.get("setup", []):
        cmd, extra = (item["cmd"], item.get("env", {})) if isinstance(item, dict) else (item, {})
        expect_fail = cmd.startswith("!")
        cmd = cmd.lstrip("!")
        env = run_env()
        env.update({k: str(v) for k, v in extra.items()})
        rc = subprocess.run(
            shlex.split(cmd), cwd=run_dir, env=env, capture_output=True, text=True
        ).returncode
        if (rc != 0) != expect_fail:
            raise RuntimeError("setup `%s` exited %d in %s" % (cmd, rc, run_dir))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="skill name, e.g. metaflow-flows")
    ap.add_argument("--round", default=datetime.date.today().isoformat())
    ap.add_argument("--only", action="append", default=[], help="prompt id(s)")
    ap.add_argument("--variant", choices=["skill", "baseline", "diagnostic", "both", "all"],
                    default="both", help="both = skill+baseline; all = skill+baseline+diagnostic")
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--timeout", type=int, default=900, help="seconds per run")
    ap.add_argument("--eval-root", default=DEFAULT_EVAL_ROOT)
    ap.add_argument("--prepare-only", action="store_true", help="build run dirs, don't launch")
    ap.add_argument("--execute", action="store_true", help="actually launch kilo")
    ap.add_argument("--account", help="email that must match `kilo profile`")
    ap.add_argument("--include-held-out", action="store_true",
                    help="FINAL CHECK ONLY: also run prompts marked held_out")
    ap.add_argument("--prompts", default="prompts.yaml",
                    help="prompt file inside <skill>/evals/ (e.g. prompts-v2.yaml)")
    ap.add_argument("--rerun", action="store_true",
                    help="re-run selected runs inside an EXISTING round (eval-bug fixes): old "
                         "run dirs are kept as *.superseded-N and the manifest gets a "
                         "`reruns` entry instead of being overwritten")
    ap.add_argument("--reason", default="", help="why (required with --rerun)")
    ap.add_argument("--budget", type=float, default=None,
                    help="hard stop: launch no new session once agent spend (sum of session "
                         "step_finish cost) in this invocation reaches this many USD")
    ap.add_argument("--max-harness-errors", type=int, default=None,
                    help="hard stop once MORE than this many sessions fail with harness errors "
                         "(non-zero exit, timeout, or no model step completed)")
    ap.add_argument("--parallel", type=int, default=6,
                    help="concurrent sessions (D39; default 6). 1 = sequential")
    args = ap.parse_args()
    if args.rerun and not (args.only and args.reason):
        sys.exit("--rerun requires --only and --reason")

    global DIAGNOSTIC_PREAMBLE
    DIAGNOSTIC_PREAMBLE = DIAGNOSTIC_PREAMBLE_TEMPLATE.format(skill=args.skill)
    paths = skill_paths(args.skill)
    evals_dir, skill_dir = paths["evals"], paths["skill"]
    if not os.path.isdir(evals_dir) or not os.path.isdir(skill_dir):
        sys.exit("unknown skill %r: need %s and %s" % (args.skill, skill_dir, evals_dir))
    with open(os.path.join(evals_dir, args.prompts), encoding="utf-8") as f:
        spec = yaml.safe_load(f)
    all_prompts = spec["prompts"]
    fixtures_dir = os.path.join(evals_dir, spec.get("fixtures_dir", "fixtures"))
    held_out = [p["id"] for p in all_prompts if p.get("held_out")]
    prompts = [p for p in all_prompts if args.include_held_out or not p.get("held_out")]
    if args.only:
        prompts = [p for p in prompts if p["id"] in args.only]
    commit = git("rev-parse", "HEAD")
    # results/ holds generated output and isn't part of what the agents see
    dirty = "\n".join(l for l in git("status", "--porcelain", "--", "skills/" + args.skill,
                                     args.skill + "/evals").splitlines()
                      if "/results/" not in l)
    variants = {"both": ["skill", "baseline"], "all": ["skill", "baseline", "diagnostic"]}.get(
        args.variant, [args.variant])
    # Rep-major order (D41): every prompt/variant gets its rep 1 before any rep 2, so drift over
    # time (rate limits, provider changes) spreads evenly across variants.
    plan = [(p, v, r) for r in range(1, args.reps + 1) for p in prompts for v in variants]
    round_dir = os.path.join(args.eval_root, args.round)
    xdg_dir = os.path.join(args.eval_root, "_empty_xdg_config")

    acct = account_status()
    print("Kilo CLI: %s" % kilo_bin())
    print("Account (kilo profile): %s, team %r, balance %s"
          % (acct.get("email"), acct.get("team"), acct.get("balance")))
    print("Credentials (kilo auth list): %s" % " ".join(acct.get("credentials", "").split()))
    print("Skill: %s  hash %s" % (skill_dir, skill_hash(skill_dir)))
    print("Repo commit: %s%s" % (commit, "  (UNCOMMITTED changes in skill/evals!)" if dirty else ""))
    print("Held out (%s): %s" % ("INCLUDED" if args.include_held_out else "excluded",
                                 ", ".join(held_out) or "none"))
    print("Run dirs: %s/<prompt>/<variant>-<rep>" % round_dir)
    print("Runs: %d  (%d prompts x %s x %d reps), model %s, timeout %ds\n"
          % (len(plan), len(prompts), "/".join(variants), args.reps, args.model, args.timeout))

    if not (args.execute or args.prepare_only):
        for p, v, r in plan:
            print("  %-22s %-8s rep%d  trigger_expected=%s" % (p["id"], v, r, p["trigger"]))
        p, v, r = plan[0]
        example_dir = os.path.join(round_dir, p["id"], "%s-%d" % (v, r))
        print("\nExample command:")
        print("  " + " ".join(shlex.quote(c) for c in build_command(
            full_prompt(p), args.model, example_dir, "ob-eval %s %s-%d" % (p["id"], v, r))))
        print("\nEnvironment overrides for every run:")
        print("  PATH=%s:$PATH  VIRTUAL_ENV=%s" % (VENV_BIN, EVAL_VENV))
        print("  METAFLOW_USER=evaluser  PIP_NO_INDEX=1  KILO_DISABLE_SKILL_SHELL=1")
        print("  XDG_CONFIG_HOME=%s   (empty: global kilo config not loaded)" % xdg_dir)
        print("  KILO_CONFIG_CONTENT=%s" % json.dumps(EVAL_PERMISSIONS))
        print("\nDry run only. Add --execute --account <email> to launch.")
        return

    if args.execute:
        if not acct.get("loggedIn"):
            sys.exit("kilo is not logged in (`kilo profile` shows no email)")
        if args.account != acct.get("email"):
            sys.exit("--account %r doesn't match kilo profile %r" % (args.account, acct.get("email")))
        if dirty:
            sys.exit("skills/%s or %s/evals has uncommitted changes; commit first so results "
                     "record an exact skill commit:\n%s" % (args.skill, args.skill, dirty))

    os.makedirs(xdg_dir, exist_ok=True)
    shash = skill_hash(skill_dir)
    manifest_path = os.path.join(round_dir, "_eval", "round.json")
    if args.execute and args.rerun:
        if not os.path.exists(manifest_path):
            sys.exit("--rerun: no existing round at %s" % round_dir)
        with open(manifest_path) as f:
            manifest = json.load(f)
        if manifest["model"] != args.model:
            sys.exit("--rerun must use the round's model %s" % manifest["model"])
        for p, v, r in plan:
            for base in (os.path.join(round_dir, p["id"]), os.path.join(round_dir, "_eval", p["id"])):
                old = os.path.join(base, "%s-%d" % (v, r))
                if os.path.exists(old):
                    n = 1
                    while os.path.exists("%s.superseded-%d" % (old, n)):
                        n += 1
                    os.rename(old, "%s.superseded-%d" % (old, n))
        manifest.setdefault("reruns", []).append({
            "runs": ["%s/%s-%d" % (p["id"], v, r) for p, v, r in plan],
            "reason": args.reason, "commit": commit, "skill_hash": shash,
            "invocation": [sys.executable] + sys.argv,
            "permissions": EVAL_PERMISSIONS,
            "at": datetime.datetime.now().isoformat(timespec="seconds"),
        })
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
    elif args.execute:
        if os.path.exists(manifest_path):
            sys.exit("round %s already exists; use a new --round, or --rerun" % args.round)
        os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
        manifest = {
            "prompts_file": args.prompts,
            "round": args.round, "harness": "kilo run", "kilo_bin": kilo_bin(),
            "model": args.model, "account": acct.get("email"),
            "balance_before": acct.get("balance"),
            "commit": commit, "skill_hash": shash,
            "invocation": [sys.executable] + sys.argv,
            "command_template": build_command("<PROMPT>", args.model, "<RUN_DIR>", "<TITLE>"),
            "env_overrides": {
                "XDG_CONFIG_HOME": xdg_dir, "KILO_CONFIG_CONTENT": EVAL_PERMISSIONS,
                "PATH_prefix": VENV_BIN, "METAFLOW_USER": "evaluser", "PIP_NO_INDEX": "1",
                "KILO_DISABLE_SKILL_SHELL": "1",
            },
            "prompts_run": [p["id"] for p in prompts], "held_out": held_out,
            "held_out_included": args.include_held_out,
            "variants": variants, "reps": args.reps, "timeout_s": args.timeout,
            "parallel": args.parallel,
            "budget_usd": args.budget, "max_harness_errors": args.max_harness_errors,
            "diagnostic_preamble": DIAGNOSTIC_PREAMBLE if "diagnostic" in variants else None,
            "per_session_permissions": "EVAL_PERMISSIONS + sibling-run deny (session_permissions, D39)",
            "started_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
    print_lock = threading.Lock()

    def log(msg):
        with print_lock:
            print(msg, flush=True)

    state = {"cost": 0.0, "harness_errors": [], "stopped": None, "launched": 0}
    state_lock = threading.Lock()

    def one(job):
        p, v, r = job
        with state_lock:
            if args.budget is not None and state["cost"] >= args.budget and not state["stopped"]:
                state["stopped"] = "budget: agent spend $%.2f >= $%.2f" % (state["cost"], args.budget)
            if args.max_harness_errors is not None and \
                    len(state["harness_errors"]) > args.max_harness_errors and not state["stopped"]:
                state["stopped"] = "harness errors: %d > %d (%s)" % (
                    len(state["harness_errors"]), args.max_harness_errors,
                    ", ".join(state["harness_errors"]))
            if state["stopped"]:
                return
            state["launched"] += 1
        run_dir = os.path.join(round_dir, p["id"], "%s-%d" % (v, r))
        if os.path.exists(run_dir):
            log("skip (exists): %s" % run_dir)
            return
        prepare(run_dir, p, v, args.skill, fixtures_dir, skill_dir)
        if args.prepare_only:
            log("prepared: %s" % run_dir)
            return
        title = "ob-eval %s %s %s-%d" % (args.round, p["id"], v, r)
        real_dir = os.path.realpath(run_dir)  # D45: match what `pwd` reports
        cmd = build_command(full_prompt(p, v), args.model, real_dir, title)
        eval_dir = os.path.join(round_dir, "_eval", p["id"], "%s-%d" % (v, r))
        os.makedirs(eval_dir)   # outside run_dir so the agent never sees it
        transcript = os.path.join(eval_dir, "events.jsonl")
        t0 = time.time()
        with open(transcript, "w", encoding="utf-8") as out, \
                open(os.path.join(eval_dir, "stderr.log"), "w") as err:
            try:
                rc = subprocess.run(cmd, cwd=real_dir, env=run_env(xdg_dir, run_dir), stdout=out,
                                    stderr=err, timeout=args.timeout).returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
        meta = {
            "prompt_id": p["id"], "variant": v, "rep": r, "round": args.round,
            "harness": "kilo", "model": args.model, "account": acct.get("email"),
            "skill_hash": shash, "run_dir": run_dir, "command": cmd, "exit": rc,
            "seconds": round(time.time() - t0, 1),
            "trigger_expected": p["trigger"],
            "triggered": detect_trigger(transcript, args.skill),
            "commit": commit,
        }
        meta["cost_usd"], meta["tokens"] = session_usage(transcript)
        meta["prompt_preamble"] = DIAGNOSTIC_PREAMBLE if v == "diagnostic" else None
        meta["harness_error"] = (rc != 0) or meta["tokens"] == 0
        with state_lock:
            state["cost"] += meta["cost_usd"]
            if meta["harness_error"]:
                state["harness_errors"].append("%s/%s-%d" % (p["id"], v, r))
        with open(os.path.join(eval_dir, "meta.json"), "w") as f:
            json.dump(meta, f, indent=2)
        log("%-22s %-8s rep%d exit=%s %5.0fs $%.3f triggered=%s"
            % (p["id"], v, r, rc, meta["seconds"], meta["cost_usd"], meta["triggered"]))

    # Parallel launch (D39). Each session has its own run dir, Metaflow datastore and
    # transcript; the order of `plan` is interleaved so skill/baseline of a prompt overlap.
    with concurrent.futures.ThreadPoolExecutor(max(1, args.parallel)) as ex:
        for fut in [ex.submit(one, job) for job in plan]:
            fut.result()

    if args.execute:
        with open(manifest_path) as f:
            manifest = json.load(f)
        now = datetime.datetime.now().isoformat(timespec="seconds")
        if args.rerun:
            manifest["reruns"][-1]["finished_at"] = now
        else:
            manifest["finished_at"] = now
            manifest["balance_after"] = account_status().get("balance")
            manifest["agent_cost_usd"] = round(state["cost"], 4)
            manifest["sessions_launched"] = state["launched"]
            manifest["sessions_planned"] = len(plan)
            manifest["harness_errors"] = state["harness_errors"]
            manifest["stopped_reason"] = state["stopped"]
        if state["stopped"]:
            print("\nSTOPPED EARLY: %s" % state["stopped"])
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
        print("\nManifest: %s" % manifest_path)


if __name__ == "__main__":
    main()
