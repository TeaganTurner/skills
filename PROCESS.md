# Process: building an agent skill in this repo

A general, reusable checklist for every skill in this repo. Each skill adapts it in its own
`<skill>/plan.md`, under a **"Process adaptations"** section that records what's different
for that skill and why: sources, scope, eval prompts, models, budgets, harness details.
Lessons learned from a specific skill go in that skill's `research/decisions.md`. Fold them
back here only once they hold in general.

Each phase ends at a **stop point**, where the user reviews before work continues. Record
every non-trivial choice in `<skill>/research/decisions.md`: date, decision, options
considered, why, what influenced it, evidence, and who decided.

## Folder contract

Each skill is independent. Nothing in one skill's folders depends on another skill's.

```
skills/<skill>/        the published skill only: SKILL.md, references/, examples/
<skill>/               everything used to build and evaluate it (never published)
  README.md            what's here, where to start, status, results, known limitations, how to rerun
  plan.md              the skill's plan, eval rules, and Process adaptations
  sources/             upstream clones for research (gitignored)
  .venv/               verification env pinned to the researched version (gitignored)
  research/            task inventory, source-cited notes, verification logs, decisions.md
  evals/               prompts*.yaml, rubric*.md, fixtures*/, results/
scripts/               shared tooling; every script takes --skill <skill>
```

## Phase 0: Setup

- [ ] Create `skills/<skill>/` and `<skill>/{research,evals}/`, with `<skill>/README.md` and
  `<skill>/plan.md`.
- [ ] Clone the upstream sources into `<skill>/sources/`, and record their commits and
  versions in `<skill>/research/notes/environment.md`.
- [ ] Build `<skill>/.venv` pinned to the researched version, and smoke-test something
  trivial.
- [ ] Decide and log:
  - scope (in depth vs brief)
  - format (portable `SKILL.md`)
  - target harnesses
  - verification environment
  - eval method and pass bar
  - the Process adaptations for this skill
- [ ] **Stop:** the plan is approved.

## Phase 1: Gather

- [ ] Map the docs and tutorials to user-phrased tasks, citing paths.
- [ ] Mine the code and tests for ground truth: validation rules, exact error messages,
  signatures. **Code wins over docs**; log every conflict.
- [ ] Mine issue trackers (read-only) for real user mistakes, with URLs. Low comment counts
  don't mean low frequency.
- [ ] Verify surprising claims by running them, and record them in a verification log.
- [ ] Write `task-inventory.md`: tasks with priority, pitfalls, evidence and an eval flag.
- [ ] **Stop:** the inventory is reviewed.

## Phase 2: Draft

- [ ] **`SKILL.md`:**
  - a `description` covering what and when, with trigger terms and the explicit
    exclusions
  - the core pattern and the hard rules
  - decision guidance, and an index of references with "read when…" guidance
- [ ] **Put anything the agent must do inside `SKILL.md`, not only in `references/`.**
  Agents act mostly on `SKILL.md`. References are for depth.
- [ ] Use placeholder names in snippets, and say "rename to what the user asked for".
- [ ] Write one runnable example per core pattern, each with `# verify:` / `# expect:`
  headers. Write examples fresh rather than copying docs.
- [ ] Mark any guidance that can't be executed in the verification environment.

## Phase 3: Verify

- [ ] `scripts/verify_examples.py --skill <skill> --docs`: every example runs and its
  expectations hold. Complete code in markdown gets linted, or must match an example
  verbatim (`<!-- verify-same-as: -->`).
- [ ] Save the output under `<skill>/research/notes/`.
- [ ] **Stop:** draft review.

## Phase 4: Eval design (freeze before round 1)

- [ ] `prompts.yaml`: user-phrased tasks that name the files and artifacts the grader needs,
  but **never the idiom**. Include:
  - negative (should-not-trigger) prompts
  - held-out prompts (`held_out: true`), run once at the end only
- [ ] Prefer **silent-failure** prompts: wrong code that still runs. Standard tasks rarely
  separate the variants on strong models.
- [ ] For each prompt, write a `_golden/` solution (must pass every automated check) and a
  `_trap/` solution (must fail one or more). Run `scripts/grade.py --skill <skill> --validate`.
- [ ] `rubric.md`: concrete FAIL conditions per item. Check each item against the shapes the
  framework *requires*.
- [ ] Commit, which freezes the set. Corrections are **new versioned files** (e.g.
  `rubric-v2.1.md`) with the reason, never edits or verdict overrides. Re-grade under both
  versions and report raw and corrected side by side.

## Phase 5: Harness

- [ ] **Sandbox outside the repo:** run dirs plus an env installed from the package index,
  so tracebacks and file paths don't point into the repo.
- [ ] **Agent isolation:**
  - no user/global agent config
  - per-session permissions
  - a **deny-list** for shell commands (allow-lists make agents believe everything is
    blocked)
  - file tools limited to the run dir under every path spelling
  - sibling run dirs denied
- [ ] **Skill delivery:**
  - copy the skill into each with-skill run, excluding OS/cache junk, and record its
    content hash
  - baselines get no copy
  - verify discovery with the harness's own tooling
- [ ] **Hard stops:** agent budget, judge budget, harness-error count.
- [ ] **Smoke test:** 1 prompt, both variants. Read the raw transcripts, check trigger
  detection against real events, and look for permission denials.
- [ ] Trigger detection counts the skill tool and **any** access to skill files, including
  via the shell.

## Phase 6: Rounds

For each round:

- [ ] Commit first: the launcher refuses uncommitted skill or eval changes.
- [ ] Variants: `skill`, `baseline`, and `diagnostic` (the prompt says "use the skill") to
  separate content from triggering. Use ≥ 5 reps per cell, rep-major order, and a weaker
  model as well as a strong one.
- [ ] Grade: automated checks, then an LLM judge (a different model from the agent, no
  tools, original prompt only).
- [ ] A human reviews every judge FAIL. Harness-caused failures are **eval bugs**: fix them,
  re-run both variants, and keep the superseded sessions and their cost.
- [ ] `scripts/audit_leakage.py --skill <skill> --rounds <round>`: 0 sensitive access and 0
  baseline exposure, or the affected sessions are invalid.
- [ ] `scripts/skill_load_report.py --skill <skill> --round <round>`: the first tool calls
  per with-skill session.
- [ ] Write the results file with:
  - commit and skill hash, model, prompts run and held out
  - the exact commands, cost and time
  - the summary table, raw vs corrected numbers
  - the failures and their causes
- [ ] **Stop:** show the summary; the user approves the next step.

## Phase 7: Refine

- [ ] Triage each failure: trigger miss / missing knowledge / salience (knowledge exists but
  not in `SKILL.md`) / misleading guidance / eval bug.
- [ ] Make **one targeted edit per round**. Re-verify, re-run under identical conditions,
  and compare before → after per prompt.
- [ ] Estimate noise from the baseline control. At 5 reps, ±1–2 sessions per cell is
  typical.

## Phase 8: Final check and release

- [ ] Run the held-out prompts once per model, with and without the skill. After that,
  they're spent.
- [ ] Update `<skill>/README.md` (status, results, **known limitations**, how to rerun) and
  the root `README.md` skills table.
- [ ] Draft the PR description from the results files, and commit.
