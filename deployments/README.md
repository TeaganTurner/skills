# `deployments/`: build and eval workspace for `outerbounds-deployments`

Everything used to build and evaluate the skill at
[`skills/outerbounds-deployments/`](../skills/outerbounds-deployments/). Nothing here is
published.

The skill teaches coding agents to create, configure, update and call **Outerbounds
Deployments**: inference services and apps launched with `outerbounds app deploy`. It does
not cover Metaflow flow deployment to schedulers (see `plan.md`, Terminology).

## Status

Phase 1 (Gather) done, awaiting inventory review: see `research/task-inventory.md`. No skill content, examples or
evals exist yet.

## Where to start

| Path | What |
| --- | --- |
| `plan.md` | goal, scope, eval rules, Process adaptations, task list |
| `research/decisions.md` | dated decision log (D01…) |
| `research/notes/environment.md` | pinned source commits, package versions, venv, smoke tests |
| `sources/` | upstream clones and user-supplied docs (gitignored) |
| `.venv/` | verification env pinned to the researched `outerbounds` version (gitignored) |
| `evals/` | prompts, rubric, fixtures, results (Phase 4 onward) |

## Rebuild the local environment

```bash
git clone https://github.com/outerbounds/inference-examples deployments/sources/inference-examples
git -C deployments/sources/inference-examples checkout <commit from environment.md>
uv venv deployments/.venv --python 3.12
uv pip install --python deployments/.venv/bin/python "outerbounds==<pin from environment.md>"
```

The two user-supplied markdown files in `sources/` aren't in git. Check their sha256
against `research/notes/environment.md`.

## Results and known limitations

None yet.
