# ob-skills

Open-source [Agent Skills](https://agentskills.io) from Outerbounds for working with
[Metaflow](https://metaflow.org).

| Skill | Status | What it does |
| --- | --- | --- |
| [`metaflow-flows`](skills/metaflow-flows/) | in development | Write, run, and test Metaflow flows locally |

## Install

Each skill is a self-contained folder. Copy or symlink it into your agent's skills directory:

```bash
# Claude Code (user-wide)
ln -s "$PWD/skills/metaflow-flows" ~/.claude/skills/metaflow-flows

# Kilo (project)
ln -s "$PWD/skills/metaflow-flows" .kilo/skills/metaflow-flows
```

## Repository layout

- `skills/<name>/`: the shipped skill (`SKILL.md`, `references/`, `examples/`)
- `research/<name>/`: task inventory and source-cited notes used to write the skill
- `evals/<name>/`: eval prompts, rubric, and dated results
- `scripts/`: example verification and eval tooling
- `PROCESS.md`: the repeatable process used to build each skill

## License

BSD 2-Clause. See [LICENSE](LICENSE).
