# Commit map: pre-rewrite → rewritten IDs

On 2026-12-01 the unpushed branches `metaflow-workflows` and `deployments` were rewritten
with `git filter-repo`, to redact local paths and the account email and to switch the
author address to the GitHub noreply address (deployments D21, metaflow-flows D51).
Every commit after `origin/main` (`c17c3ef`, unchanged) got a new ID.

Tracked files that cited old IDs (decision logs, the `skill commit` lines in
`evals/results/`, the plan) were updated to the new IDs, keeping the same abbreviation
length. Use this table to translate any old ID you find elsewhere, for example in
transcripts in the local eval-sandbox archive.

Commits are in history order. All 29 are on `deployments`; the first 18 are also on
`metaflow-workflows`.

| Date | Old (pre-rewrite) | New | Subject |
| --- | --- | --- | --- |
| 2026-11-18 | `b74e2ecfaf8b7b8223dc737880583b7dee31f46a` | `6d1feb2087cd9c0d7ce999728536452f96a2a74b` | chore: ignore source checkouts, venv, and local Metaflow data |
| 2026-11-30 | `eb07a878cc16f4309f528e8b34b6300a7077927e` | `e5179778bf2065d0af62a334833e4562dbb47168` | feat: add metaflow-flows skill draft, research notes, and frozen eval set |
| 2026-11-30 | `b381875f1f397221ef4d857114f62877fb64dcdd` | `1e24c33566ae3e0aeacc1026b06f94bd5d52532c` | fix(evals): allow read-only cat/grep, add rerun mode and grader |
| 2026-11-30 | `80c2990715d325462008307c9b7f433aee154e38` | `68c42d3fe7ceea56ad4bb88f2389dcc76999f997` | feat(evals): add v2 eval set (frozen), resume-failed rerun, grader validation |
| 2026-11-30 | `2b91419a395c000dcd6125103f20c1efe2f6905f` | `e2c567bbcb28bfb6fb841bc7df78f4cace0b646a` | fix(evals): isolated sandbox (PyPI venv outside repo) + bash deny-list |
| 2026-11-30 | `45741ceb8569b796831238bd9a3a813deca77f0f` | `1b2616cbc79085837088300d17cdfea80125480f` | evals: v2 rounds (sonnet, haiku) graded; round-1 eval bug closed |
| 2026-11-30 | `0cb7805aa19d670aa3443322593a9a0ba46c076d` | `ae3d635a5345954dfba81aa12c15baf796335b75` | evals: leakage audit, v2.1 corrected grading, parallel launcher |
| 2026-11-30 | `ff3f5da455d6f5729b24536667e3dca4b0483ea4` | `881cdf5ba93963c39e5da1b0d8c81c5a8ff78c56` | chore: ignore Kilo local data |
| 2026-11-30 | `97ffeb30711390c7cfc51c4ec5e752ab43ab3899` | `a47e657ac0660c3731c2fe12dff1aa9537b555b7` | evals: diagnostic variant, hard stops, per-session skill-load report (check run prep) |
| 2026-12-01 | `997ba2a51ad45b7f7f6097ef75424d5d1ad8a614` | `755cc5f42fabe39b37732ad3fbf65b3239a3ce8f` | evals: Haiku v2.1 check run (5 reps, skill/baseline/diagnostic) |
| 2026-12-01 | `31a2b82fe7a42bc191bb84329e17ca0ba9342914` | `c2001e1ada4886b906911e8bfc314d1ef1f00b5d` | skill: refinement 1, config-file guidance in SKILL.md (yaml_parser, --config syntax) |
| 2026-12-01 | `28188769a8defd5f057b9c6e4488ca7d4e4ff20c` | `0a05d43a4c3de2900413230e5457341a3c3a733c` | evals: refinement 1 Haiku rerun results (config fix) |
| 2026-12-01 | `5eb3e3f42b70b75536c4300c09e0d70bd79ea8ba` | `6711408be7bb4ec1da32167140d6269e01cfd475` | fix: isolation rule (realpath run dir), skill rename note for config names |
| 2026-12-01 | `ceb412f8854d8a6323dc8f94eaf766348849b1cc` | `6ef7a4a82ca0c4e9adfa7a72f8a0778ad337a8cf` | evals: final check, config confirmation (Haiku) and held-out prompts (Haiku, Sonnet) |
| 2026-12-01 | `43816c2daa1188e8b911eb98e78e523df7fb1570` | `96b9dddb43ab7d08281bc6e7b96f8a9bd519b6f5` | docs: README results and known limitations, PROCESS.md checklist, PR description draft |
| 2026-12-01 | `e46b24a50bb141eaaf4ed89e28a048ff6d8f5681` | `52b1dae50c6a0955a1254e48f81adf1145f9ca7a` | docs: correct example count in PR description |
| 2026-12-01 | `b79ec360624a53a4064bfdb9f9ac4ee4dbf6738a` | `26ae9f79342fd758fc1fcce459b6bc59fb409887` | chore: reorganize repo, published skills in skills/, per-skill work in <skill>/ |
| 2026-12-01 | `2cc139b350f24cdd251cfd39320eb0714d0d602e` | `8bb847808be4692f712c7c93479088267cccdbb5` | chore: per-skill sources/venv, metaflow-flows/README.md, root overview, general PROCESS.md |
| 2026-12-01 | `7aea95d8feb5f00d88a672502308f7a9b86c1982` | `fca7f64296abb22193da57ea43790e9baf84df79` | deployments: phase 0 setup, plan, decisions D01-D13, environment notes |
| 2026-12-01 | `e2542caf34759f7b87e319f0ac986a08f79a5b03` | `fc93c33741f2ba582b9c863f2ff6505f2c4cabe6` | deployments: phase 1 gather, docs map, code ground truth, verify log and probes, pitfalls, task inventory, D14-D15 |
| 2026-12-01 | `29eff053fec1ab6443fd6c817731826a55259366` | `bcbf4dfbcb5c29b2ccd664853658a1372e0f9e9b` | skill: outerbounds-deployments draft (SKILL.md, 9 references, 7 examples), offline verifier, D16-D19 |
| 2026-12-01 | `e3d9af06a25588960a1308937d3b3744ddbb10f9` | `3a58f46f4840787ea20eb6b1253e3baed8f442be` | chore: .gitignore covers root sources/, venv/, .ob_apps/ and *.pyc |
| 2026-12-01 | `3f8cde242eacf8a8f53e017accbb3804d193001a` | `5200967d3725366eecec5b1b4bdbb80e9b6d6249` | privacy: redact personal paths and account email in metaflow-flows results and logs (metaflow-flows D51, deployments D20) |
| 2026-12-01 | `dd14ad3a9b94e3f52a177c909a55cf6ad5f5a3de` | `a4ae3718eace6efebd9c2fe1bad23e76329d6331` | fix: verify_deployments and the trap probe keep temp files in one scratch dir removed at exit |
| 2026-12-01 | `731b298f08cf748f19628fc04c60e94506e0d80a` | `afe694773032564f0104b35fd5598bc0a7faa677` | docs: handoff READMEs (root install/layout/tooling; workspace where-to-start, limitations, rerun) |
| 2026-12-01 | `004e1b5984430901b8fd6bdd02d6d291ad0e1bee` | `756c5f233556b4079646900e7c685445344a4482` | checks: handoff verification outputs (metaflow-flows 15/0, outerbounds-deployments 62/0, verifier traps 12/12 caught) |
| 2026-12-01 | `4022a962c6e058c55fc7c57c94b817cfb253db18` | `34602d8645d849b7f4cbe875f46820db129b5b8e` | deployments: drop undocumented debug variable; cite the outerbounds package by path, option and short error string only |
| 2026-12-01 | `e8da99ae6b9f80efd9ac117f93e1793c1fc5b9de` | `76ceab95d098e225a5945a55d5e3a63d26935a7e` | docs: combined PR description for both skills; D21 handoff decisions |
| 2026-12-01 | `9b7c150a7450f9a9f1c02bd2468e4e3c82e0a6f0` | `21076cf4ee957a8e8d58af1d4b3298af582bf787` | checks: rerun handoff verification (metaflow-flows 15/0, outerbounds-deployments 62/0, traps 12/12) and regenerate probe outputs |
