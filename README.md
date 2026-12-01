# ob-skills

Open-source [Agent Skills](https://agentskills.io) from Outerbounds for working with
[Metaflow](https://metaflow.org) and the [Outerbounds](https://outerbounds.com) platform.
Each skill teaches a coding agent (Claude Code, Kilo, Codex and others) to do one job well.
Every skill's examples are verified against a pinned package version, and a skill is
marked "evaluated" only after agent evals with and without it. The Status column says
which.

## Skills

| Skill | Purpose | Status | Build and eval workspace |
| --- | --- | --- | --- |
| [`metaflow-flows`](skills/metaflow-flows/) | Write, run, test and debug Metaflow flows locally (Metaflow 2.19) | v1, evaluated | [`metaflow-flows/`](metaflow-flows/) (status, results, limitations, how to rerun) |
| [`outerbounds-deployments`](skills/outerbounds-deployments/) | Create, configure and call Outerbounds Deployments (inference services and apps via `outerbounds app deploy`; outerbounds 0.12.56) | draft, unevaluated | [`deployments/`](deployments/) (status, known limitations) |

## Install

Each published skill is a self-contained folder under `skills/`, in the portable Agent
Skills format: `SKILL.md` with `name` and `description` frontmatter, plus `references/`
and `examples/`. Copy or symlink it into your agent's skills directory:

```bash
# Claude Code (user-wide)
ln -s "$PWD/skills/metaflow-flows" ~/.claude/skills/metaflow-flows
ln -s "$PWD/skills/outerbounds-deployments" ~/.claude/skills/outerbounds-deployments

# Kilo (project)
mkdir -p .kilo/skills
ln -s "$PWD/skills/metaflow-flows" .kilo/skills/metaflow-flows
ln -s "$PWD/skills/outerbounds-deployments" .kilo/skills/outerbounds-deployments
```

`outerbounds-deployments` assumes the `outerbounds` CLI is installed and configured
(`pip install outerbounds`, then `outerbounds configure` with the string from the
Outerbounds UI).

The agent loads a skill when a task matches its `description`. If it doesn't, name the
skill in your prompt (for example, "use the metaflow-flows skill"). Each skill's workspace
README lists known limitations.

## Folder layout

Every top-level folder stands on its own. A skill's published folder and its workspace
depend only on each other and on the shared `scripts/`.

```
skills/                     published skills only (this is what users install)
  metaflow-flows/           SKILL.md, references/, examples/
  outerbounds-deployments/  SKILL.md, references/, examples/ (one folder per deployable app)
metaflow-flows/             build and eval workspace for skills/metaflow-flows (not part of the installed skill)
  README.md                 start here: status, results, known limitations, how to rerun
  plan.md                   plan, eval rules, and this skill's Process adaptations
  sources/ .venv/           upstream clones and verification env (gitignored)
  research/ evals/          notes and decision log; prompts, rubrics, fixtures, results
deployments/                build workspace for skills/outerbounds-deployments (same shape;
                            evals/ is empty until that skill is evaluated)
scripts/                    shared tooling; every script takes --skill <name>
PROCESS.md                  general checklist for building any skill in this repo
LICENSE                     BSD 2-Clause
```

A new skill `<name>` adds `skills/<name>/` and a workspace `<name>/` with the same shape.
Its source clones go in `<name>/sources/`. (`deployments/` is the one exception: its skill is
named `outerbounds-deployments`. The eval scripts will need a workspace mapping before its
evals run; see `deployments/research/decisions.md` D07.)

Results files record redacted paths: `$TMPDIR` for the eval sandbox, `<repo>` for the
checkout, and `<kilo-account-email>` for the billing account.

## Shared tooling

All scripts in `scripts/` take `--skill <name>` and resolve paths to `skills/<name>/` and
`<name>/evals/`. Run each with that skill's verification venv
(`<workspace>/.venv/bin/python`):

| Script | Does |
| --- | --- |
| `verify_examples.py` | runs every example in `skills/<name>/examples/` and checks the code embedded in its markdown |
| `verify_deployments.py` | deployment checks used by `verify_examples.py` for example folders: config and CLI validation against the pinned `outerbounds` package, a local serve from the real code package, clients against a mock endpoint (offline, no credentials) |
| `run_evals.py` | launches headless agent sessions (Kilo CLI) in a sandbox outside the repo, with and without the skill; budget, harness-error and parallelism controls |
| `grade.py` | applies frozen automated checks plus an LLM-judge rubric; `--validate` proves the checks pass golden and fail trap solutions |
| `compare_grades.py` | raw vs corrected gradings side by side |
| `audit_leakage.py` | scans transcripts for access outside each session's run dir |
| `skill_load_report.py` | the first tool calls of each with-skill session (did it load `SKILL.md`?) |

## Building a new skill

Follow [`PROCESS.md`](PROCESS.md), the general phase-by-phase checklist with stop points.
Record what's different for a specific skill in its workspace `plan.md` under "Process
adaptations". See [`metaflow-flows/plan.md`](metaflow-flows/plan.md) for an example.

## License

BSD 2-Clause. See [LICENSE](LICENSE).
