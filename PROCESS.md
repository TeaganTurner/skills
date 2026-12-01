# Process: building an Outerbounds agent skill

A reusable checklist, distilled from building `metaflow-flows`. Each phase ends at a **stop
point**, where the user reviews before work continues. Record every non-trivial choice in
`<skill>/research/decisions.md` with: date, decision, options considered, why, what
influenced it, evidence, and who decided.

## Phase 0: Setup

- [ ] Clone the sources into `sources/` (gitignored), and record their commits and versions
  in `<skill>/research/notes/environment.md`.
- [ ] Create `skills/<skill>/` (published) and `<skill>/{research,evals}/` (never published).
  `scripts/` is shared: every script takes `--skill <skill>`.
- [ ] Build a verification venv pinned to the researched version, and smoke-test a tutorial.
- [ ] Decide and log: scope (deep vs brief), format (portable `SKILL.md`), target harnesses,
  verification environment, eval method and pass bar.
- [ ] **Stop:** the plan is approved.

## Phase 1: Gather

- [ ] Map the docs and tutorials to user-phrased tasks (`notes/docs-task-map.md`), citing
  paths.
- [ ] Mine the code and tests for ground truth: lint rules, exact error messages,
  signatures, supported graph shapes (`notes/code-ground-truth.md`). **Code wins over
  docs**; log every conflict.
- [ ] Mine GitHub issues, read-only, for real user mistakes, with URLs
  (`notes/github-pitfalls.md`). Low comment counts don't mean low frequency.
- [ ] Verify surprising claims by running them, and record them in `notes/verify-log.md`.
- [ ] Write `task-inventory.md`: 20–30 tasks with priority (P0/P1/P2/light), pitfalls,
  evidence and an eval flag.
- [ ] **Stop:** the inventory is reviewed.

## Phase 2: Draft

- [ ] **`SKILL.md`:**
  - a `description` covering what and when, with trigger terms and the explicit
    exclusions
  - a minimal flow and the P0 hard rules
  - a decision table, the workflow, and an index of references with "read when…" guidance
- [ ] **Put anything the agent must do inside `SKILL.md`, not only in `references/`.**
  Agents act mostly on `SKILL.md` (D42, D47). References are for depth.
- [ ] Use placeholder names in snippets, and say "rename to what the user asked for" (D44).
- [ ] Write one runnable example per core pattern, each with `# verify:` / `# expect:`
  headers. Write examples fresh rather than copying docs.
- [ ] Remote and production content stays brief, marked as unexecuted.

## Phase 3: Verify

- [ ] `scripts/verify_examples.py --skill <skill> --docs`: every example runs and its expectations hold.
  Complete flows in markdown get linted, or must match an example verbatim
  (`<!-- verify-same-as: -->`).
- [ ] Save the output under `<skill>/research/notes/`.
- [ ] **Stop:** draft review.

## Phase 4: Eval design (freeze before round 1)

- [ ] `prompts.yaml`: user-phrased tasks that name the files and artifacts the grader needs,
  but **never the idiom**. Include:
  - negative (should-not-trigger) prompts
  - 3 **held-out** prompts (`held_out: true`), run once at the end only
- [ ] Prefer **silent-failure** prompts: wrong code that still runs. These discriminate;
  standard tasks usually don't (round 1: 100% vs 98%).
- [ ] For each prompt, write a `_golden/` solution (must pass every automated check) and a
  `_trap/` solution (must fail one or more). Run `grade.py --validate`.
- [ ] `rubric.md`: concrete FAIL conditions per item. Check each item against the shapes the
  framework *requires*: v2's R07 penalized a mandatory pattern (D38).
- [ ] Commit, which freezes the set. Corrections are **new versioned files** (e.g.
  `rubric-v2.1.md`) with the reason, never edits or verdict overrides. Re-grade under both
  versions and report raw and corrected side by side.

## Phase 5: Harness

- [ ] **Sandbox outside the repo:** run dirs plus a venv from the package index, not the
  editable source clone, so tracebacks don't point into the repo (D33).
- [ ] **Agent isolation:**
  - empty `XDG_CONFIG_HOME`, so the user's global config isn't loaded
  - permissions via `KILO_CONFIG_CONTENT`
  - a **bash deny-list**, not an allow-list: denied commands read as "all bash denied" and
    agents give up (D22, D28, D32)
  - `external_directory` allowing the run dir under **both** path spellings, i.e. launch
    at `realpath` (D45)
  - sibling run dirs denied
- [ ] **Skill delivery:**
  - the skill is **copied** into `<run>/.kilo/skills/`, with its content hash recorded
  - baselines get no copy
  - check with `kilo debug skill`
- [ ] **Hard stops:** `--budget`, `--max-harness-errors`, `--judge-budget`.
- [ ] **Smoke test:** 1 prompt, both variants. Read the raw transcripts, check trigger
  detection against real events, and look for permission denials.
- [ ] Trigger detection counts the `skill` tool and **any** access to skill files, including
  `cat` via bash (D35, D44).

## Phase 6: Rounds

For each round:

- [ ] Commit first: the launcher refuses uncommitted skill or eval changes.
- [ ] Launch with the variants `skill` and `baseline`, plus `diagnostic` (prompt says "use the
  skill") to separate content from triggering (D41). Use ≥ 5 reps per cell, rep-major order,
  and a weaker model as well as a strong one.
- [ ] Grade: automated checks, then the LLM judge (a different model from the agent, all tools
  denied, the original prompt only).
- [ ] A human reviews every judge FAIL. Harness-caused failures are **eval bugs**: fix them,
  re-run both variants with `--rerun`, and keep the superseded sessions and their cost.
- [ ] `audit_leakage.py --rounds <round>`: 0 sensitive access and 0 baseline exposure, or the
  affected sessions are invalid.
- [ ] `skill_load_report.py`: the first N tool calls per with-skill session.
- [ ] Write the results file with:
  - commit and skill hash, model, prompts run and held out
  - the exact commands, cost and time
  - the summary table, raw vs corrected numbers
  - the failures and their causes
- [ ] **Stop:** show the summary; the user approves the next step.

## Phase 7: Refine

- [ ] Triage each failure: trigger miss / missing knowledge / salience (knowledge exists but
  not in `SKILL.md`) / misleading guidance / eval bug. Diagnostic sessions tell content from
  triggering.
- [ ] Make **one targeted edit per round**. Re-verify the examples, then re-run under
  identical conditions and compare before → after per prompt.
- [ ] Treat ±1–2 sessions per cell (at 5 reps) as noise. The baseline is the control: if it
  moves, that's the noise level.

## Phase 8: Final check and release

- [ ] Run the held-out prompts once, on each model, with and without the skill. After that,
  they're spent.
- [ ] Update `README.md`: status, results summary, **known limitations**.
- [ ] Draft the PR description from the results files, and commit.

## Costs for reference (`metaflow-flows`)

Haiku sessions cost about $0.008 each, Sonnet sessions about $0.10–0.25, and the Opus judge
about $0.03 per session. A 90-session Haiku round costs about $3.30 with judging. The whole
`metaflow-flows` eval cost about $27.
