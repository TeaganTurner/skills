Add the first two Outerbounds Agent Skills: `metaflow-flows` (v1, evaluated) and `outerbounds-deployments` (draft, unevaluated)

## Problem

Coding agents write plausible but wrong Metaflow and Outerbounds code. Most of the
mistakes don't raise an error: a config key with a typo is ignored, a server bound to
`127.0.0.1` deploys and then never becomes ready, and an endpoint left on the default
Browser auth can't be called from a script. The public docs repeat several of these
mistakes. This repo has no skills yet, so agents have nothing correct to load.

## Change

Two skills in the portable Agent Skills format (`SKILL.md` plus `references/` and
`examples/`), each with a separate build workspace that is never published.

**`skills/metaflow-flows/`: v1, evaluated (Metaflow 2.19.41)**
- Covers writing, running, testing and debugging flows locally: graph shapes, artifacts,
  `Parameter`/`Config`/`IncludeFile`, the reliability decorators, `@pypi`/`@conda`,
  `@card`, the Client and Runner APIs, `resume`, `spin`, and custom decorators.
- `SKILL.md` has 10 hard rules. There are 10 references and 13 example files (12 flows
  plus a pytest suite).
- Remote compute and production scheduling are pointers only.
- The workspace `metaflow-flows/` holds the research, a frozen eval suite (v1, v2, and the
  v2.1 corrected grading), the results and a decision log (D01-D51).

**`skills/outerbounds-deployments/`: draft, unevaluated (`outerbounds==0.12.56`)**
- Covers apps and inference endpoints launched with `outerbounds app deploy`: config file
  vs CLI flags, the start command, auth (including `BrowserAndApi` for a UI and an API on
  one app), calling endpoints from scripts and from flows on Kubernetes or Argo,
  resources/GPUs/compute pools, replicas and autoscaling, dependencies and images, which
  files ship, secrets and environment variables.
- Stable URLs, Postgres (marked unverified), project/branch and `AppDeployer` get brief
  references. Project/branch ends with a hand-off to a future Outerbounds projects skill.
- `SKILL.md` has 14 hard rules, 9 references, and 7 example folders. Each folder deploys
  as-is: app, `config.yaml` or `deploy.sh`, and a client where relevant.
- **The skill follows the package code where the docs disagree.** Corrections include:
  - the auth value is spelled `BrowserAndApi`
  - YAML tags are one-key dicts, and `--tag k=v` on the CLI
  - `--compute-pools` is repeated, not comma-separated
  - there are no `--pypi`/`--conda` flags
  - `package.suffixes` replaces the default file types rather than adding to them
  - bare memory/disk numbers mean MiB
  - `--` and a config `commands:` list can't both be given

  Each correction was reproduced offline (`deployments/research/notes/verify-log.md`).
- The workspace `deployments/` holds the plan, research notes, offline probes and a decision
  log (D01-D21). Its `evals/` folder is empty.

**Shared**
- `PROCESS.md` is the phase-by-phase checklist used for both skills.
- `scripts/` contains:
  - `verify_examples.py`
  - new `verify_deployments.py`, which handles example folders and only loads when one
    is present, so flow-only skills are unaffected
  - `run_evals.py`: a `kilo run` launcher with sandbox isolation and budget stops
  - `grade.py`: frozen checks plus an LLM judge, and `--validate` against golden and
    trap solutions
  - `compare_grades.py`, `audit_leakage.py`, `skill_load_report.py`

## Results (`metaflow-flows` only)

Fresh isolated `kilo run` sessions, with and without the skill. Each was graded by
re-running the produced code, plus an Opus judge on a frozen rubric. A human reviewed every
judge FAIL.

| Eval | Model | With skill | Without skill |
| --- | --- | --- | --- |
| v1: 15 tasks + 4 should-not-trigger | Sonnet 5.5 | 100%, trigger 19/19 | 98% |
| v2.1: 6 harder prompts × 5 reps | Haiku 5.5 | 96% | 96% |
| v2.1 diagnostic ("use the skill") | Haiku 5.5 | 100% | n/a |
| Held-out: 3 unseen prompts × 1 rep | Sonnet 5.5 | 100% | 95% |
| Held-out: 3 unseen prompts × 1 rep | Haiku 5.5 | 85% | 95% |

- Strong models need little help on common tasks; the gains are in specific gotchas.
- On small models the main weakness is triggering: Haiku loaded `SKILL.md` before writing
  code in 7-17 of 30 sessions per round.
- Transcript audits found no access to the repo or credentials, and no skill exposure in
  baseline sessions.
- Total eval spend was about $27.

`outerbounds-deployments` has **no eval results**. Eval design (prompts, rubric, harness)
is Phases 4-8 of `deployments/plan.md`, not this PR.

## Tests

- `metaflow-flows/.venv/bin/python scripts/verify_examples.py --skill metaflow-flows --docs`
  → **15 checked, 0 failed**. Output in
  `metaflow-flows/research/notes/verify-2026-12-01-handoff.txt`.
- `deployments/.venv/bin/python scripts/verify_examples.py --skill outerbounds-deployments --docs`
  → **62 checked, 0 failed**. Output in `deployments/research/notes/verify-2026-12-01-handoff.txt`.
  This runs offline, with no credentials and no network. For each example it:
  - validates the config with the package's own validator, and flags unknown keys
  - parses every `outerbounds app` command with the real CLI (never invoked), then merges
    and validates it
  - builds the real code package, extracts it, runs the start commands from it, probes the
    port, and requires a `0.0.0.0` bind
  - runs clients against a mock endpoint that requires `x-api-key`, in Kubernetes-style
    env mode, config-file mode, and a no-token mode that must fail
  - runs the flow example locally
  - checks every YAML, CLI and Python snippet in the markdown
- `deployments/.venv/bin/python deployments/research/probes/probe_verifier_traps.py`
  → **12 of 12** deliberately broken copies are caught (dropped `.py`, `127.0.0.1` bind,
  typo key, `BrowserAndAPI`, client without the header, comma pools, `--` plus `commands:`,
  `disk: 100`, and four bad docs snippets).
- `scripts/grade.py --skill metaflow-flows --validate` for `prompts-v2.yaml` and
  `prompts-v2.1.yaml`: every check passes its golden solution and fails its trap.
- The `verify_examples.py` change was checked against metaflow-flows: status, names and
  modes are identical to the last saved log.

## Notes

- **The deployments skill is a draft.** Nothing was deployed to a real Outerbounds
  platform. These are marked unverified in the skill and listed in
  `deployments/README.md`:
  - the `ui-`/`api-` URLs
  - how secret keys become environment variables
  - whether a deployed app gets Metaflow credentials automatically
  - Postgres details
  - the in-cluster URL needing no auth
  - that a wrong bind causes the readiness timeout
- **Proprietary package.** The deployments research cites `outerbounds` /
  `ob-metaflow-extensions` by file path, option name and short error string only. No
  package code or tutorial code is copied. The verifier calls a few internal entry points
  (the click command's `make_context`, `AppConfig`, `CodePackager`) so that it validates
  with the real parser. That may break on a CLI upgrade, so re-run it after any version
  bump.
- **Naming.** The skill is `outerbounds-deployments`, so it doesn't compete with
  Kubernetes/Vercel "deployments" when agents pick a skill. Its workspace is
  `deployments/`. The eval scripts still assume workspace == skill name. They will need
  the mapping in `deployments/research/decisions.md` D07 before deployments evals run.
- **Privacy.** Results files are redacted (`$TMPDIR`, `<repo>`, `<kilo-account-email>`).
  Branch history was rewritten before pushing to remove local paths and the account email.
- **Not in this PR:**
  - deployments evals and live spot-checks
  - in-depth remote/production Metaflow
  - triggering-focused tuning of the `metaflow-flows` description
  - the AWS role override for deployments

## Review guide

1. `skills/outerbounds-deployments/SKILL.md` and `skills/metaflow-flows/SKILL.md`,
   especially the `description` and the hard rules.
2. `deployments/README.md` and `metaflow-flows/README.md`: status, known limitations and
   how to rerun.
3. Root `README.md` and `PROCESS.md`.
4. Optional: the decision logs (`*/research/decisions.md`; entries marked "Agent" were the
   agent's own calls), `deployments/research/notes/code-ground-truth.md`, and the
   metaflow-flows eval results.
