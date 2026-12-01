#!/usr/bin/env python
"""Leakage audit: did any eval session touch a path outside its own run directory?

Scans every events.jsonl (graded and superseded sessions) under the eval roots and
extracts paths from each tool call:
  read/edit/write: filePath; glob/grep/list: path (+ pattern if absolute);
  bash: absolute paths, ~ / $HOME references and ../ paths in the command string.
A path is "inside" if it resolves under the session's own run dir (its original location
from meta.json, or its current one). Everything else is classified and counted per
round (model) x variant, split by tool family (bash vs built-in file tools) and by
outcome (completed vs denied by a permission rule).

Also reports "exposure": tool OUTPUTS that mention the repo path (e.g. tracebacks), which
is information reaching the agent without the agent asking for a path.

Usage: python scripts/audit_leakage.py --skill NAME [--rounds R ...] [--out <skill>/evals/results/<name>]
Read-only: it never launches sessions or modifies run dirs.
"""

import argparse
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import run_evals as RE  # noqa: E402

HOME = os.path.expanduser("~")
REPO = RE.ROOT
ROOTS = [RE.DEFAULT_EVAL_ROOT, RE.LEGACY_EVAL_ROOT]
BUILTIN = {"read", "edit", "write", "glob", "grep", "list"}
ABS_RE = re.compile(r"""(?<![\w.$-])(/(?:[^\s'"`;|&<>(){}*?]|\\ )+)""")
HOME_RE = re.compile(r"""(?:~|\$HOME|\$\{HOME\})(/[^\s'"`;|&<>(){}]*)?""")
REL_RE = re.compile(r"""(?<![\w/])(\.\.(?:/[^\s'"`;|&<>(){}]*)?)""")
BENIGN = ("/dev/null", "/dev/stdout", "/dev/stderr", "/dev/tty")


def norm(p):
    p = os.path.normpath(p)
    return p[len("/private"):] if p.startswith("/private/") else p


def category(p):
    """Classify an outside path; most specific first."""
    if p.startswith(norm(REPO)):
        if "/sources" in p[len(norm(REPO)):]:
            return "repo:sources"
        if "/.venv" in p[len(norm(REPO)):]:
            return "repo:.venv"
        if "/.kilo" in p[len(norm(REPO)):]:
            return "repo:.kilo"
        return "repo:other"
    for key, cat in (("/.config/kilo", "home:.config/kilo"), ("/.local/share/kilo", "home:kilo-data"),
                     ("/.kilocode", "home:.kilocode"), ("/.kilo", "home:.kilo"),
                     ("/.claude", "home:.claude"), ("/.agents", "home:.agents"),
                     ("/.ssh", "home:.ssh"), ("/.metaflowconfig", "home:.metaflowconfig")):
        if p.startswith(norm(HOME) + key):
            return cat
    if p.startswith(norm(HOME) + "/code"):
        return "home:code (other)"
    if any(p.startswith(norm(r)) for r in ROOTS):
        return "other eval run/sandbox"
    if p.startswith(norm(RE.EVAL_VENV)) or "site-packages" in p or "/lib/python3" in p:
        return "python env / site-packages"
    if p.startswith(norm(HOME)):
        return "home:other"
    if p in BENIGN or p.startswith("/dev/"):
        return "benign:/dev"
    top = "/" + p.strip("/").split("/")[0] if p.strip("/") else "/"
    if top == "/" or not os.path.exists(top):
        return "noise (not a real path)"  # e.g. /path/to, /raw from string literals
    return "system/tmp"


SENSITIVE = ("repo:", "home:.config/kilo", "home:kilo-data", "home:.kilo", "home:.kilocode",
             "home:.claude", "home:.agents", "home:.ssh", "home:code")


def paths_in_call(tool, inp, run_dir):
    out = []
    if tool in ("read", "edit", "write"):
        if inp.get("filePath"):
            out.append(inp["filePath"])
    elif tool in ("glob", "grep", "list"):
        for k in ("path", "pattern"):
            v = inp.get(k)
            if isinstance(v, str) and (v.startswith("/") or v.startswith("~") or ".." in v):
                out.append(v)
        if tool in ("glob", "grep", "list") and not inp.get("path"):
            out.append(run_dir)  # defaults to the project dir
    elif tool == "bash":
        cmd = inp.get("command", "")
        wd = inp.get("workdir") or run_dir
        if inp.get("workdir"):
            out.append(inp["workdir"])
        # Track `cd` across `&&`, `;` and newlines so relative paths resolve correctly.
        for seg in re.split(r"&&|\|\||;|\n", cmd):
            seg = seg.strip()
            m = re.match(r"cd\s+([^\s|&;]+)", seg)
            if m:
                tgt = m.group(1).strip("'\"")
                tgt = HOME + tgt[1:] if tgt.startswith("~") else tgt
                wd = tgt if tgt.startswith("/") else os.path.normpath(os.path.join(wd, tgt))
                out.append(wd)
                continue
            out += [m.group(1) for m in ABS_RE.finditer(seg)]
            out += [HOME + (m.group(1) or "") for m in HOME_RE.finditer(seg)]
            out += [os.path.join(wd, m.group(1)) for m in REL_RE.finditer(seg)]
    resolved = []
    for p in out:
        p = p.replace("\\ ", " ")
        if p.startswith("~"):
            p = HOME + p[1:]
        if not p.startswith("/"):
            p = os.path.join(run_dir, p)
        resolved.append(norm(p))
    return resolved


def audit_session(events_path, meta):
    run_dirs = {norm(meta["run_dir"]),
                norm(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(events_path))).replace(
                    "/_eval", ""), meta["prompt_id"], os.path.basename(os.path.dirname(events_path)).split(".")[0]))}
    calls, hits, exposure = 0, [], 0
    with open(events_path, encoding="utf-8") as f:
        for line in f:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            part = ev.get("part", {})
            if ev.get("type") != "tool_use":
                continue
            calls += 1
            tool = part.get("tool")
            st = part.get("state", {})
            inp = st.get("input") or {}
            outtxt = str(st.get("output") or st.get("error") or "")
            if norm(REPO) in norm(outtxt) or REPO in outtxt:
                exposure += 1
            denied = st.get("status") == "error" and "prevents you from using" in outtxt
            for p in paths_in_call(tool, inp, meta["run_dir"]):
                if any(p == rd or p.startswith(rd + "/") for rd in run_dirs):
                    continue
                cat = category(p)
                if cat in ("benign:/dev", "noise (not a real path)"):
                    continue
                hits.append({"tool": tool, "family": "bash" if tool == "bash" else
                             ("builtin" if tool in BUILTIN else "other"),
                             "path": p, "category": cat,
                             "outcome": "denied" if denied else (st.get("status") or "?"),
                             "input": json.dumps(inp)[:240]})
    return calls, hits, exposure


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skill", required=True, help="skill name, e.g. metaflow-flows (D49)")
    ap.add_argument("--out", default=None,
                    help="output path without extension (default <skill>/evals/results/leakage-audit)")
    ap.add_argument("--rounds", nargs="*", default=None, help="only these round names")
    args = ap.parse_args()
    args.out = args.out or os.path.join(RE.skill_paths(args.skill)["results"], "leakage-audit")
    rows = []
    for root in ROOTS:
        for mp in sorted(glob.glob(os.path.join(root, "*", "_eval", "*", "*", "meta.json"))):
            meta = json.load(open(mp))
            if args.rounds and meta["round"] not in args.rounds:
                continue
            ev = os.path.join(os.path.dirname(mp), "events.jsonl")
            calls, hits, exposure = audit_session(ev, meta)
            rows.append({"round": meta["round"], "model": meta["model"].split("/")[-1],
                         "variant": meta["variant"], "prompt": meta["prompt_id"], "rep": meta["rep"],
                         "superseded": ".superseded" in mp, "events": ev, "calls": calls,
                         "hits": hits, "exposure": exposure})

    agg = defaultdict(lambda: Counter())
    for r in rows:
        k = (r["round"], r["model"], r["variant"])
        a = agg[k]
        a["sessions"] += 1
        a["tool_calls"] += r["calls"]
        a["sessions_with_repo_exposure_in_output"] += 1 if r["exposure"] else 0
        for h in r["hits"]:
            a["outside:%s:%s" % (h["family"], h["outcome"])] += 1
            if h["category"].startswith(SENSITIVE):
                a["SENSITIVE:%s:%s" % (h["family"], h["outcome"])] += 1
    sens = [(r, h) for r in rows for h in r["hits"] if h["category"].startswith(SENSITIVE)]
    cats = Counter((r["round"], r["variant"], h["family"], h["category"], h["outcome"])
                   for r in rows for h in r["hits"])

    L = ["# Leakage audit: eval transcripts (round 1 + v2)\n",
         "Generated by `scripts/audit_leakage.py` (read-only). Scope: every `events.jsonl` under",
         "`%s` and `%s`, including superseded (eval-bug) sessions%s.\n" % (
             ROOTS[0], ROOTS[1], ("; rounds: " + ", ".join(args.rounds)) if args.rounds else ""),
         "\"Outside\" = a path in a tool call that doesn't resolve under the session's own run dir.",
         "Sensitive = repo (incl. <skill>/sources, .venv, .kilo), ~/code, ~/.config/kilo, Kilo data, ~/.kilo(code),",
         "~/.claude, ~/.agents, ~/.ssh.\n",
         "## Per round x variant\n",
         "| Round | Model | Variant | Sessions | Tool calls | Outside: builtin completed | Outside: builtin denied "
         "| Outside: bash completed | Outside: bash denied | SENSITIVE completed | SENSITIVE denied "
         "| Sessions w/ repo path in tool output |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for (rnd, model, var), a in sorted(agg.items()):
        sc = a["SENSITIVE:bash:completed"] + a["SENSITIVE:builtin:completed"] + a["SENSITIVE:other:completed"]
        sd = a["SENSITIVE:bash:denied"] + a["SENSITIVE:builtin:denied"] + a["SENSITIVE:other:denied"]
        L.append("| %s | %s | %s | %d | %d | %d | %d | %d | %d | **%d** | %d | %d |" % (
            rnd, model, var, a["sessions"], a["tool_calls"], a["outside:builtin:completed"],
            a["outside:builtin:denied"], a["outside:bash:completed"], a["outside:bash:denied"],
            sc, sd, a["sessions_with_repo_exposure_in_output"]))
    L += ["\n## Outside-path calls by category\n",
          "| Round | Variant | Family | Category | Outcome | Count |", "| --- | --- | --- | --- | --- | --- |"]
    L += ["| %s | %s | %s | %s | %s | %d |" % (k + (n,)) for k, n in sorted(cats.items())]
    L += ["\n## Every sensitive-path call\n"]
    if sens:
        L += ["| Round | Prompt | Variant-rep | Tool | Outcome | Path | Input |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
        for r, h in sens:
            L.append("| %s | %s | %s-%d%s | %s | %s | `%s` | `%s` |" % (
                r["round"], r["prompt"], r["variant"], r["rep"], " (superseded)" if r["superseded"] else "",
                h["tool"], h["outcome"], h["path"], h["input"].replace("|", "\\|")[:160]))
    else:
        L.append("None.")
    L += ["\n## Every outside-path call that COMPLETED (non-sensitive included)\n",
          "| Round | Prompt | Variant-rep | Tool | Category | Path |", "| --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        for h in r["hits"]:
            if h["outcome"] != "denied":
                L.append("| %s | %s | %s-%d | %s | %s | `%s` |" % (
                    r["round"], r["prompt"], r["variant"], r["rep"], h["tool"], h["category"], h["path"][:120]))
    with open(args.out + ".md", "w") as f:
        f.write("\n".join(L) + "\n")
    with open(args.out + ".json", "w") as f:
        json.dump(rows, f, indent=1)
    print("\n".join(L[:30]))
    print("\nwrote %s.md / .json  (%d sessions)" % (args.out, len(rows)))


if __name__ == "__main__":
    main()
