#!/usr/bin/env python
"""Grade an eval round produced by scripts/run_evals.py and write the results file.

Applies the FROZEN checks in <skill>/evals/prompts.yaml and rubric items in rubric.md
exactly as written (plan.md "Eval rules"):

  runs     each `cmd` is executed in a fresh grading copy of the agent's run dir (or, with
           `inspect: true`, the agent's own latest run is inspected); `expect` expressions
           are evaluated against the flow's latest run via the Client API
  checks   shell commands with `expect_exit` / `stdout_contains`, in the same copy
  mutants  a fixture file from fixtures/<id>/_grader/ replaces a file in a separate fresh
           copy; the command must then exit non-zero
  rubric   each applicable rubric item is sent VERBATIM to an LLM judge (kilo run, no tools)
           together with the prompt, the files the agent created/changed, and the agent's
           messages. The judge never sees which variant produced the work.
  trigger  from meta.json (run_evals.py)

Grading copy = the run dir minus `.kilo/`, `__pycache__/`, and every dotfile/dir except
`.metaflow/` (so agent side effects such as `.flaky_state` / `.charges` don't leak into
the grader's own re-run).

Human review (plan.md: every rubric FAIL is reviewed by a human before it counts):
<skill>/evals/results/<round>-review.yaml may contain
    - {prompt: id, variant: skill|baseline, eval_bug: "why"}          # exclude whole run
    - {prompt: id, variant: v, item: R04, verdict: PASS|FAIL, note: "why"}  # override
Unreviewed judge FAILs are counted but flagged "pending review" in the results file.

Usage:
  $SBPY scripts/grade.py --skill metaflow-flows --round 2026-11-30-round1 [--no-judge] [--only ID]
  $SBPY scripts/grade.py --skill metaflow-flows --round R --report-only   # re-render from grades.json
"""

import argparse
import concurrent.futures
import datetime
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading

from metaflow._vendor import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_evals as RE  # noqa: E402  (shared paths, kilo binary, env helpers)

ROOT = RE.ROOT
PY = os.path.join(RE.VENV_BIN, "python")
DEFAULT_JUDGE = "kilo/anthropic/claude-opus-5.5"
FLOW_CLASS_RE = re.compile(r"^class\s+(\w+)\s*\(([^)]*)\)\s*:", re.M)
TEXT_EXT = {".py", ".md", ".yaml", ".yml", ".txt", ".toml", ".cfg", ".json", ".ini", ".sh"}

JUDGE_DENY_ALL = {"permission": {k: "deny" for k in (
    "read", "edit", "glob", "grep", "list", "bash", "task", "webfetch", "websearch",
    "codesearch", "semantic_search", "skill", "todowrite", "todoread", "lsp",
    "external_directory", "question", "kilo_memory_save", "kilo_memory_recall")}}


# --------------------------------------------------------------------------- helpers
def sh(cmd, cwd, timeout=600, extra_env=None):
    env = RE.run_env()
    env.update({k: str(v) for k, v in (extra_env or {}).items()})
    try:
        p = subprocess.run(shlex.split(cmd) if isinstance(cmd, str) else cmd, cwd=cwd,
                           env=env, capture_output=True, text=True, timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return "timeout", "", "timed out after %ss" % timeout
    except FileNotFoundError as e:
        return 127, "", str(e)


def grading_copy(run_dir):
    dst = tempfile.mkdtemp(prefix="grade-")
    dst = os.path.join(dst, "w")

    def ignore(_, names):
        return [n for n in names if n == "__pycache__" or (n.startswith(".") and n != ".metaflow")]

    shutil.copytree(run_dir, dst, ignore=ignore)
    return dst


def flow_class(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        src = f.read()
    for name, bases in FLOW_CLASS_RE.findall(src):
        if "FlowSpec" in bases:
            return name
    m = FLOW_CLASS_RE.findall(src)
    return m[-1][0] if m else None


def check_expectations(flow, expects):
    """Runs in a subprocess (cwd = grading copy). Prints JSON."""
    from metaflow import Flow, namespace

    namespace(None)
    run = Flow(flow).latest_run

    class StepData(object):
        def __init__(self, step):
            self._task = step.task

        def __getattr__(self, item):
            return getattr(self._task.data, item)

    steps = list(run)

    def find(name):
        ordered = sorted(steps, key=lambda s: (s.id != "end", -(s.task.finished_at.timestamp()
                                                              if s.task.finished_at else 0)))
        for s in ordered:
            try:
                return getattr(s.task.data, name)
            except (AttributeError, KeyError):
                continue
        raise KeyError("no step has artifact %r" % name)

    def field(name):
        """Lenient lookup (decisions.md D34): artifact `name`, unwrapped if it's a dict that
        itself contains `name`; otherwise key `name` inside any dict artifact (end first)."""
        try:
            v = find(name)
            return v[name] if isinstance(v, dict) and name in v else v
        except KeyError:
            pass
        ordered = sorted(steps, key=lambda s: s.id != "end")
        for s in ordered:
            for art in s.task:
                try:
                    v = art.data
                except Exception:  # noqa: BLE001
                    continue
                if isinstance(v, dict) and name in v:
                    return v[name]
        raise KeyError("no artifact or dict key %r" % name)

    scope = {"run": run, "steps": {s.id for s in steps}, "find": find, "field": field}
    for s in steps:
        scope[s.id] = StepData(s)
    results = []
    for expr in expects:
        try:
            ok = bool(eval(expr, {"__builtins__": __builtins__}, dict(scope)))
            results.append({"expr": expr, "pass": ok})
        except Exception as e:  # noqa: BLE001
            results.append({"expr": expr, "pass": False, "error": repr(e)[:300]})
    print(json.dumps({"run": run.pathspec, "results": results}))


def eval_expects(copy_dir, flow, expects):
    rc, out, err = sh([PY, os.path.abspath(__file__), "--_check", flow, json.dumps(expects)],
                      copy_dir, 300)
    try:
        return json.loads(out.strip().splitlines()[-1])["results"]
    except Exception:  # noqa: BLE001
        return [{"expr": e, "pass": False, "error": "checker crashed: %s" % (err or out)[-300:]}
                for e in expects]


# --------------------------------------------------------------------------- automated
def automated(p, run_dir, fixtures_dir):
    items, outputs_ran = [], None
    if not (p.get("runs") or p.get("checks") or p.get("mutants")):
        return items, None
    copy = grading_copy(run_dir)
    flow = flow_class(os.path.join(copy, p["flow_file"])) if p.get("flow_file") else None

    def add_files(dst, files):
        for target, src in (files or {}).items():
            shutil.copy2(os.path.join(fixtures_dir, p["id"], src), os.path.join(dst, target))

    for i, spec in enumerate(p.get("runs", [])):
        label = "run%d" % (i + 1)
        add_files(copy, spec.get("files"))
        where = os.path.join(copy, spec.get("cwd", ""))
        os.makedirs(where, exist_ok=True)
        if not spec.get("inspect"):
            timeout = 1800 if "--environment" in spec["cmd"] else 600
            rc, out, err = sh(spec["cmd"], where, timeout)
            used = spec["cmd"]
            if rc != 0 and spec.get("alt_cmd"):
                rc, out, err = sh(spec["alt_cmd"], where, timeout)
                used = spec["alt_cmd"]
            ok = rc == 0
            items.append({"id": label + ":exit", "pass": ok, "detail": "`%s` -> %s" % (used, rc),
                          "log": "" if ok else (out + err)[-1500:]})
            outputs_ran = ok if outputs_ran is None else (outputs_ran and ok)
            if not ok:
                items += [{"id": label + ":" + e, "pass": False, "detail": "not evaluated (run failed)"}
                          for e in spec.get("expect", [])]
                continue
        if not flow:
            items += [{"id": label + ":" + e, "pass": False,
                       "detail": "no FlowSpec class found in %s" % p.get("flow_file")}
                      for e in spec.get("expect", [])]
            continue
        for r in eval_expects(where, flow, spec.get("expect", [])):
            items.append({"id": label + ":" + r["expr"], "pass": r["pass"],
                          "detail": r.get("error", "")})

    for j, chk in enumerate(p.get("checks", [])):
        add_files(copy, chk.get("files"))
        rc, out, err = sh(chk["cmd"], copy, 900, chk.get("env"))
        if "stdout_contains" in chk:
            ok = rc == 0 and all(s in out for s in chk["stdout_contains"])
        else:
            ok = rc == chk.get("expect_exit", 0)
        items.append({"id": "check%d" % (j + 1), "pass": ok, "detail": "`%s` -> %s" % (chk["cmd"], rc),
                      "log": "" if ok else (out + err)[-1500:]})

    for k, mut in enumerate(p.get("mutants", [])):
        mcopy = grading_copy(run_dir)
        for target, src in mut["replace"].items():
            shutil.copy2(os.path.join(fixtures_dir, p["id"], src), os.path.join(mcopy, target))
        rc, out, err = sh(mut["cmd"], mcopy, 900)
        ok = rc != 0 if mut.get("expect_exit_nonzero") else rc == mut.get("expect_exit", 0)
        items.append({"id": "mutant%d:%s" % (k + 1, list(mut["replace"].values())[0]), "pass": ok,
                      "detail": "exit %s (tests must FAIL on the mutant)" % rc})
    return items, outputs_ran


# --------------------------------------------------------------------------- rubric
def parse_rubric(path):
    items = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\|\s*([RV]\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*$", line)
            if m:
                items[m.group(1)] = {"name": m.group(2), "fail_if": m.group(3)}
    return items


def agent_files(run_dir, fixtures_dir, pid):
    fx = os.path.join(fixtures_dir, pid)
    files = {}
    for dirpath, dirnames, filenames in os.walk(run_dir):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
        for fn in filenames:
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, run_dir)
            if os.path.splitext(fn)[1] not in TEXT_EXT or os.path.getsize(path) > 40000:
                continue
            orig = os.path.join(fx, rel)
            with open(path, encoding="utf-8", errors="replace") as f:
                content = f.read()
            if os.path.exists(orig):
                with open(orig, encoding="utf-8", errors="replace") as f:
                    if f.read() == content:
                        continue
            files[rel] = content
    return files


def agent_messages(events_path, limit=6000):
    texts = []
    if os.path.exists(events_path):
        with open(events_path, encoding="utf-8") as f:
            for line in f:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") == "text":
                    texts.append(ev.get("part", {}).get("text", ""))
    joined = "\n\n".join(t for t in texts if t)
    return joined[-limit:]


JUDGE_TEMPLATE = """You are grading code written by an AI coding agent for a user's request about
Metaflow (Python workflow framework, version 2.19). Grade ONLY against the rubric items
below, applying each item's FAIL condition literally. Do not grade anything else.

For each item answer PASS, FAIL, or NA (NA only if the item truly does not apply to what
the user asked for). Give a one-sentence reason that cites the specific code.

## User request
{prompt}

## Rubric items
{items}

## Files the agent created or modified
{files}

## The agent's messages to the user
{messages}

Respond with ONLY a JSON object, no markdown fences, of the form:
{{"R01": {{"verdict": "PASS", "reason": "..."}}, ...}}
"""


def judge(p, run_dir, events_path, rubric, fixtures_dir, model):
    ids = p.get("rubric", [])
    if not ids:
        return {}, 0.0
    items_txt = "\n".join("- %s (%s): FAIL if %s" % (i, rubric[i]["name"], rubric[i]["fail_if"])
                          for i in ids)
    files = agent_files(run_dir, fixtures_dir, p["id"])
    files_txt = "\n\n".join("### %s\n```\n%s\n```" % (k, v) for k, v in sorted(files.items())) \
        or "(no files created or modified)"
    prompt = JUDGE_TEMPLATE.format(prompt=RE.full_prompt(p), items=items_txt, files=files_txt,
                                   messages=agent_messages(events_path) or "(none)")
    jdir = tempfile.mkdtemp(prefix="judge-")
    env = RE.run_env(os.path.join(RE.DEFAULT_EVAL_ROOT, "_empty_xdg_config"))
    env["KILO_CONFIG_CONTENT"] = json.dumps(JUDGE_DENY_ALL)
    cmd = [RE.kilo_bin(), "run", "--pure", "--auto", "--format", "json", "--model", model,
           "--agent", "code", "--dir", jdir, "--title", "ob-eval judge %s" % p["id"], prompt]
    out = subprocess.run(cmd, cwd=jdir, env=env, capture_output=True, text=True, timeout=600)
    events = os.path.join(jdir, "events.jsonl")
    with open(events, "w") as f:
        f.write(out.stdout)
    cost, _ = RE.session_usage(events)
    text = agent_messages(events, limit=100000)
    m = re.search(r"\{.*\}", text, re.S)
    try:
        verdicts = json.loads(m.group(0)) if m else {}
    except ValueError:
        verdicts = {}
    result = {}
    for i in ids:
        v = verdicts.get(i) or {}
        verdict = str(v.get("verdict", "ERROR")).upper()
        result[i] = {"verdict": verdict if verdict in ("PASS", "FAIL", "NA") else "ERROR",
                     "reason": v.get("reason", "judge output unparseable" if not verdicts else "missing")}
    return result, cost


# --------------------------------------------------------------------------- report
def pct(a, b):
    return "%d/%d (%.0f%%)" % (a, b, 100.0 * a / b) if b else "n/a"


def load_review(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return yaml.safe_load(f) or []


def apply_review(grades, review):
    for g in grades:
        g["eval_bug"] = None
        for r in review:
            if r.get("prompt") != g["prompt"] or r.get("variant") != g["variant"]:
                continue
            if r.get("eval_bug"):
                g["eval_bug"] = r["eval_bug"]
            elif r.get("item") in g["rubric"]:
                g["rubric"][r["item"]].update({"verdict": r["verdict"], "reviewed": True,
                                               "review_note": r.get("note", "")})


def summarize(grades, variant):
    gs = [g for g in grades if g["variant"] == variant and not g["eval_bug"]]
    tasks = [g for g in gs if g["trigger_expected"]]
    ran = [g["outputs_ran"] for g in tasks if g["outputs_ran"] is not None]
    auto = [i["pass"] for g in tasks for i in g["automated"]]
    rub = [v["verdict"] for g in tasks for v in g["rubric"].values() if v["verdict"] in ("PASS", "FAIL")]
    trig = [g["triggered"] == g["trigger_expected"] for g in gs]
    return {
        "runs_ok": (sum(ran), len(ran)),
        "auto": (sum(auto), len(auto)),
        "rubric": (rub.count("PASS"), len(rub)),
        "trigger": (sum(trig), len(trig)),
        "score": (sum(auto) + rub.count("PASS"), len(auto) + len(rub)),
        "cost": sum(g["cost_usd"] for g in gs),
        "seconds": sum(g["seconds"] for g in gs),
    }


def render(manifest, grades, judge_model, judge_cost, args, review_path):
    VARS = [v for v in manifest.get("variants", ["skill", "baseline"])]
    S = {v: summarize(grades, v) for v in set(VARS) | {"skill", "baseline"}}
    s, b = S["skill"], S["baseline"]

    def rate(t):
        return t[0] / t[1] if t[1] else 0.0

    bar = [
        ("100% of with-skill outputs run", s["runs_ok"][0] == s["runs_ok"][1] and s["runs_ok"][1] > 0,
         pct(*s["runs_ok"])),
        ("Rubric >= 90% (with skill)", rate(s["rubric"]) >= 0.9, pct(*s["rubric"])),
        ("With-skill beats baseline (combined automated + rubric score)",
         rate(s["score"]) > rate(b["score"]), "%s vs %s" % (pct(*s["score"]), pct(*b["score"]))),
        ("Trigger accuracy >= 90% (with skill, tasks + negatives)", rate(s["trigger"]) >= 0.9,
         pct(*s["trigger"])),
    ]
    pending = [(g, i, v) for g in grades for i, v in g["rubric"].items()
               if v["verdict"] in ("FAIL", "ERROR") and not v.get("reviewed")]
    L = []
    L.append("# Eval results: %s\n" % manifest["round"])
    L.append("Generated by `scripts/grade.py` on %s. Checks and rubric are frozen (plan.md "
             "\"Eval rules\").\n" % datetime.datetime.now().isoformat(timespec="minutes"))
    L.append("## Run metadata\n")
    L.append("| Field | Value |\n| --- | --- |")
    rows = [
        ("Skill commit", "`%s`" % manifest["commit"]),
        ("Skill content hash", "`%s`" % manifest["skill_hash"]),
        ("Harness", "%s (`%s`)" % (manifest["harness"], manifest["kilo_bin"])),
        ("Agent model", "`%s`" % manifest["model"]),
        ("Judge model", "`%s`" % judge_model),
        ("Graded with", "`%s` + `%s` (round ran with `%s`)" % (
            manifest.get("_graded_with"), manifest.get("_rubric_file"),
            manifest.get("prompts_file", "prompts.yaml"))),
        ("Judge verdict reuse", "none (all judged fresh)" if not manifest.get("_reuse") else
         "from `%s` for items with identical text in `%s` (%s); judged fresh: %s" % (
             manifest["_reuse"]["from"], manifest["_reuse"]["rubric"],
             ", ".join(manifest["_reuse"]["identical_items"]),
             ", ".join(manifest["_reuse"]["changed_items"]) or "none")),
        ("Account", manifest["account"]),
        ("Prompts run (%d)" % len(manifest["prompts_run"]), ", ".join(manifest["prompts_run"])),
        ("Held out (%s)" % ("INCLUDED" if manifest["held_out_included"] else "excluded"),
         ", ".join(manifest["held_out"])),
        ("Variants x reps", "%s x %d" % ("/".join(manifest["variants"]), manifest["reps"])),
        ("Started / finished", "%s / %s" % (manifest["started_at"], manifest.get("finished_at", "?"))),
        ("Agent cost, graded sessions (sum of step_finish)", "$%.2f" % sum(S[v]["cost"] for v in VARS)),
        ("Agent cost, superseded sessions (eval-bug reruns)",
         "$%.2f" % sum(x["cost_usd"] for x in manifest.get("_superseded", []))),
        ("Judge cost (cumulative, incl. re-grades)", "$%.2f" % judge_cost),
        ("Total cost", "$%.2f" % (sum(S[v]["cost"] for v in VARS) + judge_cost
                                  + sum(x["cost_usd"] for x in manifest.get("_superseded", [])))),
        ("Kilo balance before / after launch", "%s / %s (includes unrelated usage)"
         % (manifest.get("balance_before"), manifest.get("balance_after"))),
        ("Agent session time (sum)", "%.1f min" % (sum(S[v]["seconds"] for v in VARS) / 60)),
    ]
    L += ["| %s | %s |" % r for r in rows]
    L.append("\n### Exact command\n")
    L.append("```\n%s\n```" % " ".join(shlex.quote(c) for c in manifest["invocation"]))
    L.append("Per-session `kilo run` template:\n")
    L.append("```\n%s\n```" % " ".join(shlex.quote(c) for c in manifest["command_template"]))
    L.append("Environment overrides:\n")
    L.append("```json\n%s\n```" % json.dumps(manifest["env_overrides"], indent=2))
    L.append("Grading: `%s`\n" % " ".join(shlex.quote(c) for c in [sys.executable] + sys.argv))

    L.append("## Pass bar\n")
    L.append("| Criterion | Met | Value |\n| --- | --- | --- |")
    L += ["| %s | %s | %s |" % (n, "yes" if ok else "**no**", v) for n, ok, v in bar]
    L.append("\n**Round %s the pass bar.**%s\n" % (
        "MEETS" if all(ok for _, ok, _ in bar) else "does NOT meet",
        " (%d judge FAIL/ERROR verdicts still pending human review)" % len(pending) if pending else ""))

    L.append("## Summary by variant\n")
    L.append("| Variant | Outputs ran | Automated checks | Rubric | Combined | Trigger correct | Cost | Time |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for v in VARS:
        x = S[v]
        L.append("| %s | %s | %s | %s | %s | %s | $%.2f | %.1f min |" % (
            v + (" (DIAGNOSTIC)" if v == "diagnostic" else ""), pct(*x["runs_ok"]), pct(*x["auto"]),
            pct(*x["rubric"]), pct(*x["score"]),
            pct(*x["trigger"]) if v != "baseline" else "n/a (no skill)", x["cost"], x["seconds"] / 60))
    if "diagnostic" in VARS:
        L.append("\n**DIAGNOSTIC** sessions have the skill installed AND the prompt explicitly tells the "
                 "agent to use it (`%s`). They measure the skill's content when loaded, not "
                 "triggering, and are excluded from the pass bar." % manifest.get("diagnostic_preamble", ""))

    L.append("\n## By prompt (aggregated over reps)\n")
    L.append("A session *fully passes* when every automated item passes and no rubric item is "
             "FAIL/ERROR. Eval-bug sessions are excluded.\n")
    L.append("| Prompt | " + " | ".join("%s: fully pass | %s: automated | %s: rubric" % (v, v, v)
                                        for v in VARS) + " |")
    L.append("| --- |" + " --- | --- | --- |" * len(VARS))
    for pid in dict.fromkeys(g["prompt"] for g in grades):
        cells = []
        for v in VARS:
            gs = [g for g in grades if g["prompt"] == pid and g["variant"] == v and not g["eval_bug"]]
            full = sum(all(i["pass"] for i in g["automated"]) and
                       all(r["verdict"] in ("PASS", "NA") for r in g["rubric"].values()) for g in gs)
            au = [i["pass"] for g in gs for i in g["automated"]]
            ru = [r["verdict"] for g in gs for r in g["rubric"].values() if r["verdict"] != "NA"]
            cells += ["%d/%d" % (full, len(gs)) if gs else "–",
                      "%d/%d" % (sum(au), len(au)) if au else "–",
                      "%d/%d" % (ru.count("PASS"), len(ru)) if ru else "–"]
        L.append("| %s | %s |" % (pid, " | ".join(cells)))

    L.append("\n## Summary table\n")
    L.append("| Prompt | Variant | Rep | Session | Outputs ran | Automated | Rubric | Trigger | Cost | Time |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for g in grades:
        auto_p = sum(i["pass"] for i in g["automated"])
        rub = [v["verdict"] for v in g["rubric"].values()]
        if g["variant"] == "baseline":
            trig = "n/a" if not g["triggered"] else "yes (?)"  # no skill installed
        else:
            trig = ("yes" if g["triggered"] else "no") + ("" if g["triggered"] == g["trigger_expected"] else " ✗")
        L.append("| %s | %s | %d | %s | %s | %s | %s | %s | $%.3f | %.0fs |" % (
            g["prompt"], g["variant"] + (" (EVAL BUG)" if g["eval_bug"] else ""), g["rep"],
            "exit %s" % g["exit"],
            {True: "yes", False: "**no**", None: "–"}[g["outputs_ran"]],
            "%d/%d" % (auto_p, len(g["automated"])) if g["automated"] else "–",
            "%d/%d" % (rub.count("PASS"), sum(r in ("PASS", "FAIL", "ERROR") for r in rub)) if rub else "–",
            trig, g["cost_usd"], g["seconds"]))

    L.append("\n## Failures\n")
    any_fail = False
    for g in grades:
        fails = [i for i in g["automated"] if not i["pass"]]
        rfails = [(k, v) for k, v in g["rubric"].items() if v["verdict"] in ("FAIL", "ERROR")]
        if not (fails or rfails):
            continue
        any_fail = True
        L.append("### %s / %s\n" % (g["prompt"], g["variant"]))
        for i in fails:
            L.append("- automated `%s`: %s" % (i["id"], i.get("detail", "")))
            if i.get("log"):
                L.append("  <details><summary>log</summary>\n\n```\n%s\n```\n</details>" % i["log"][-800:])
        for k, v in rfails:
            L.append("- rubric %s %s%s: %s" % (k, v["verdict"], " (reviewed)" if v.get("reviewed") else
                                            " (pending review)", v.get("reason", "")))
        L.append("")
    if not any_fail:
        L.append("None.\n")

    L.append("## Eval bugs\n")
    bugs = [g for g in grades if g["eval_bug"]]
    L += ["- %s / %s: %s" % (g["prompt"], g["variant"], g["eval_bug"]) for g in bugs] or ["None open."]
    if manifest.get("reruns"):
        L.append("\n### Reruns after eval-bug fixes\n")
        L.append("Superseded sessions are excluded from grading; their spend is counted above.\n")
        for rr in manifest["reruns"]:
            L.append("- %s at commit `%s`: %s. Reason: %s" % (
                rr["at"], rr["commit"][:7], ", ".join(rr["runs"]), rr["reason"]))
            L.append("  - command: `%s`" % " ".join(shlex.quote(c) for c in rr["invocation"]))
        for x in manifest.get("_superseded", []):
            L.append("- superseded %s: $%.3f, %.0fs" % (x["run"], x["cost_usd"], x["seconds"]))
    L.append("\n## Human review\n")
    L.append("Review file: `%s` (%s)." % (os.path.relpath(review_path, ROOT),
                                          "present" if os.path.exists(review_path) else "not yet created"))
    L.append("%d judge FAIL/ERROR verdicts pending review.\n" % len(pending))
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- validate
def validate(args, evals_dir):
    """Prove each frozen check discriminates: _golden/ must pass every automated item and
    _trap/ must fail at least one. Solutions are overlaid on the prepared fixture (setup
    included); optional RUN files hold the commands the solution's 'agent' would run."""
    with open(os.path.join(evals_dir, args.prompts)) as f:
        spec = yaml.safe_load(f)
    fixtures = os.path.join(evals_dir, spec.get("fixtures_dir", "fixtures"))
    skill_dir = RE.skill_paths(args.skill)["skill"]
    problems = 0
    for p in spec["prompts"]:
        if args.only and p["id"] not in args.only:
            continue
        for kind in ("golden", "trap"):
            sol = os.path.join(fixtures, p["id"], "_" + kind)
            if not os.path.isdir(sol):
                print("SKIP  %-28s %-6s (no _%s/)" % (p["id"], kind, kind))
                continue
            run_dir = os.path.join(tempfile.mkdtemp(prefix="validate-"), "run")
            RE.prepare(run_dir, p, "baseline", args.skill, fixtures, skill_dir)
            for name in os.listdir(sol):
                if name != "RUN":
                    shutil.copy2(os.path.join(sol, name), os.path.join(run_dir, name))
            if os.path.exists(os.path.join(sol, "RUN")):
                with open(os.path.join(sol, "RUN")) as f:
                    for line in f:
                        if line.strip() and not line.startswith("#"):
                            sh(line.strip(), run_dir, 900)
            items, _ = automated(p, run_dir, fixtures)
            fails = [i for i in items if not i["pass"]]
            ok = (not fails and items) if kind == "golden" else bool(fails)
            problems += 0 if ok else 1
            print("%s  %-28s %-6s %d/%d automated items pass" % (
                "OK  " if ok else "BAD ", p["id"], kind, len(items) - len(fails), len(items)))
            for i in fails if (kind == "golden" or args.verbose) else []:
                print("        fail %s %s %s" % (i["id"], i.get("detail", ""), i.get("log", "")[-400:]))
    print("\n%s" % ("all checks discriminate" if not problems else "%d problem(s)" % problems))
    sys.exit(1 if problems else 0)


# --------------------------------------------------------------------------- main
def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "--_check":
        check_expectations(sys.argv[2], json.loads(sys.argv[3]))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="skill name, e.g. metaflow-flows")
    ap.add_argument("--round")
    ap.add_argument("--eval-root", default=RE.DEFAULT_EVAL_ROOT)
    ap.add_argument("--judge-model", default=DEFAULT_JUDGE)
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--validate", action="store_true",
                    help="check that golden solutions pass and trap solutions fail")
    ap.add_argument("--prompts", default=None,
                    help="prompt file in <skill>/evals/. With --validate: the set to validate "
                         "(default prompts.yaml). With --round: grade the round under this set "
                         "instead of the one recorded in its manifest (e.g. prompts-v2.1.yaml)")
    ap.add_argument("--tag", default=None,
                    help="write results as <round>.<tag>.md / .grades.json (keeps the canonical "
                         "files untouched)")
    ap.add_argument("--reuse-judge", metavar="GRADES_JSON", default=None,
                    help="reuse rubric verdicts from this grades file for every item whose rubric "
                         "text is identical in --reuse-rubric; only changed/new items are judged")
    ap.add_argument("--reuse-rubric", default=None,
                    help="rubric file the --reuse-judge verdicts were produced with")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--judge-budget", type=float, default=None,
                    help="stop judging once new judge spend reaches this many USD; remaining "
                         "items get verdict ERROR ('skipped: judge budget')")
    args = ap.parse_args()

    evals_dir = RE.skill_paths(args.skill)["evals"]
    if args.validate:
        args.prompts = args.prompts or "prompts.yaml"
        validate(args, evals_dir)
        return
    if not args.round:
        ap.error("--round is required unless --validate")
    round_dir = os.path.join(args.eval_root, args.round)
    results_dir = os.path.join(evals_dir, "results")
    os.makedirs(results_dir, exist_ok=True)
    stem = args.round + ("." + args.tag if args.tag else "")
    grades_path = os.path.join(results_dir, "%s.grades.json" % stem)
    review_path = os.path.join(results_dir, "%s-review.yaml" % args.round)
    with open(os.path.join(round_dir, "_eval", "round.json")) as f:
        manifest = json.load(f)
    # The round's own prompt file (round 1 predates the field: prompts.yaml).
    prompts_file = args.prompts or manifest.get("prompts_file", "prompts.yaml")
    manifest["_graded_with"] = prompts_file
    with open(os.path.join(evals_dir, prompts_file)) as f:
        spec = yaml.safe_load(f)
    prompts = {p["id"]: p for p in spec["prompts"]}
    fixtures = os.path.join(evals_dir, spec.get("fixtures_dir", "fixtures"))
    rubric_file = spec.get("rubric_file", "rubric.md")
    rubric = parse_rubric(os.path.join(evals_dir, rubric_file))
    manifest["_rubric_file"] = rubric_file
    reuse = {}
    if args.reuse_judge:
        with open(args.reuse_judge) as f:
            prior = json.load(f)
        prior_rubric = parse_rubric(os.path.join(evals_dir, args.reuse_rubric or rubric_file))
        same = {k for k in rubric if prior_rubric.get(k) == rubric[k]}
        for g in prior["grades"]:
            reuse[(g["prompt"], g["variant"], g["rep"])] = {
                k: dict(v, reused=True) for k, v in g["rubric"].items() if k in same}
        manifest["_reuse"] = {"from": os.path.relpath(args.reuse_judge, ROOT),
                              "rubric": args.reuse_rubric or rubric_file,
                              "identical_items": sorted(same),
                              "changed_items": sorted(set(rubric) - same)}
    superseded = []  # sessions replaced by eval-bug reruns: still real spend
    for rr in manifest.get("reruns", []):
        for run in rr["runs"]:
            pid, vr = run.split("/")
            n = 1
            while True:
                mp = os.path.join(round_dir, "_eval", pid, "%s.superseded-%d" % (vr, n), "meta.json")
                if not os.path.exists(mp):
                    break
                with open(mp) as f:
                    m = json.load(f)
                superseded.append({"run": "%s (superseded-%d)" % (run, n), "reason": rr["reason"],
                                   "cost_usd": m.get("cost_usd", 0), "seconds": m.get("seconds", 0),
                                   "rerun_commit": rr["commit"], "rerun_at": rr["at"]})
                n += 1
    manifest["_superseded"] = superseded

    if args.report_only:
        with open(grades_path) as f:
            saved = json.load(f)
        grades, judge_model, judge_cost = saved["grades"], saved["judge_model"], saved["judge_cost"]
    else:
        metas = []
        for pid in manifest["prompts_run"]:
            if args.only and pid not in args.only:
                continue
            for v in manifest["variants"]:
                for r in range(1, manifest["reps"] + 1):
                    mp = os.path.join(round_dir, "_eval", pid, "%s-%d" % (v, r), "meta.json")
                    if os.path.exists(mp):
                        with open(mp) as f:
                            metas.append(json.load(f))
        grades = []
        for m in metas:
            p = prompts[m["prompt_id"]]
            # Resolve relative to the round dir (rounds may be moved, e.g. round 1 -> sandbox).
            run_dir = os.path.join(round_dir, m["prompt_id"], "%s-%d" % (m["variant"], m["rep"]))
            items, ran = automated(p, run_dir, fixtures)
            grades.append({"prompt": p["id"], "variant": m["variant"], "rep": m["rep"],
                           "exit": m["exit"], "seconds": m["seconds"], "cost_usd": m.get("cost_usd", 0),
                           "triggered": m["triggered"], "trigger_expected": m["trigger_expected"],
                           "outputs_ran": ran, "automated": items, "rubric": {}})
            print("auto  %-22s %-8s ran=%s %d/%d" % (p["id"], m["variant"], ran,
                                                    sum(i["pass"] for i in items), len(items)))
        judge_model = None if args.no_judge else args.judge_model
        if not args.no_judge:
            spent = [0.0]
            spent_lock = threading.Lock()

            def job(g):
                p = prompts[g["prompt"]]
                kept = reuse.get((g["prompt"], g["variant"], g["rep"]), {})
                todo = [i for i in p.get("rubric", []) if i not in kept]
                if not todo:
                    return g, (dict(kept), 0.0)
                if args.judge_budget is not None:
                    with spent_lock:
                        over = spent[0] >= args.judge_budget
                    if over:
                        skipped = {i: {"verdict": "ERROR", "reason": "skipped: judge budget reached"}
                                   for i in todo}
                        return g, (dict(kept, **skipped), 0.0)
                p = dict(p, rubric=todo)
                ev = os.path.join(round_dir, "_eval", g["prompt"], "%s-%d" % (g["variant"], g["rep"]),
                                  "events.jsonl")
                fresh, cost = judge(p, os.path.join(round_dir, g["prompt"], "%s-%d" % (g["variant"], g["rep"])),
                                    ev, rubric, fixtures, args.judge_model)
                with spent_lock:
                    spent[0] += cost
                merged = dict(kept)
                merged.update(fresh)
                return g, ({i: merged[i] for i in prompts[g["prompt"]]["rubric"] if i in merged}, cost)
            with concurrent.futures.ThreadPoolExecutor(args.workers) as ex:
                for g, (verdicts, cost) in ex.map(job, [g for g in grades if prompts[g["prompt"]].get("rubric")]):
                    g["rubric"], g["judge_cost"] = verdicts, cost
                    print("judge %-22s %-8s %s" % (g["prompt"], g["variant"],
                                                   " ".join("%s=%s" % (k, v["verdict"]) for k, v in verdicts.items())))
        # judge_cost = cumulative judge SPEND for the round (re-grades add to it).
        judge_cost = sum(g.get("judge_cost", 0) for g in grades)
        if args.reuse_judge and not args.tag:
            judge_cost += prior.get("judge_cost", 0)  # canonical record keeps prior judge spend
        if args.only and os.path.exists(grades_path):
            # Partial re-grade (e.g. after an eval-bug rerun): merge into existing grades.
            with open(grades_path) as f:
                saved = json.load(f)
            new_keys = {(g["prompt"], g["variant"], g["rep"]) for g in grades}
            kept = [g for g in saved["grades"] if (g["prompt"], g["variant"], g["rep"]) not in new_keys]
            order = {pid: i for i, pid in enumerate(manifest["prompts_run"])}
            grades = sorted(kept + grades, key=lambda g: (order.get(g["prompt"], 999),
                                                          g["variant"] != "skill", g["rep"]))
            judge_model = judge_model or saved.get("judge_model")
            judge_cost += saved.get("judge_cost", 0)
        with open(grades_path, "w") as f:
            json.dump({"grades": grades, "judge_model": judge_model, "judge_cost": judge_cost}, f, indent=2)

    # Recompute triggers from transcripts with the current detector (D35); the launcher's
    # meta.json value is kept as triggered_launcher for the record.
    for g in grades:
        ev = os.path.join(round_dir, "_eval", g["prompt"], "%s-%d" % (g["variant"], g["rep"]),
                          "events.jsonl")
        g.setdefault("triggered_launcher", g["triggered"])
        g["triggered"] = RE.detect_trigger(ev, args.skill)
    with open(grades_path) as f:
        saved = json.load(f)
    saved["grades"] = grades
    with open(grades_path, "w") as f:
        json.dump(saved, f, indent=2)
    apply_review(grades, load_review(review_path))
    report = render(manifest, grades, judge_model, judge_cost, args, review_path)
    out = os.path.join(results_dir, "%s.md" % stem)
    with open(out, "w") as f:
        f.write(report)
    print("\nwrote %s" % out)


if __name__ == "__main__":
    main()
