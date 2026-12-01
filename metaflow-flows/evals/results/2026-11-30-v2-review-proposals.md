# v2 review proposals (both v2 rounds)

**Status 2026-12-01 (decisions.md D38):** the user chose NOT to override verdicts. P1 (R07)
and D34 are handled by `rubric-v2.1.md` + `prompts-v2.1.yaml` and a full re-grade; raw and
corrected numbers are in `2026-11-30-v2-raw-vs-v2.1.md`. P2 confirmations remain pending.

Nothing in this file is applied yet. Confirmed items move into `<round>-review.yaml`, and
rubric changes need a dated decisions.md entry plus a re-grade (Eval rule 2).

## P1. R07 is wrong for `v2-foreach-conditional-skip` (proposed rubric defect)

R07 was copied verbatim from v1, where switches are top-level. Its FAIL conditions "fakes a
skip by running the step and doing nothing" and "adds a join after a switch" contradict the
**only valid shape** for this prompt. Inside a foreach the join is the foreach's own join,
and Metaflow rejects a conditional path that goes straight into a join ("A conditional path
cannot lead directly to a join step … introduce an intermediate, unconditional step"). The
validated golden solution (`fixtures-v2/v2-foreach-conditional-skip/_golden/enrich_flow.py`)
uses exactly this passthrough + join shape.

The judge applied R07 inconsistently. Among Haiku sessions with the identical passthrough +
join shape, skill-1 and skill-3 PASSED while skill-2 and baseline-1/2/3 FAILED. All 5 R07
FAILs across both rounds cite only the passthrough step or the join.

| Round | Session | R07 | Reason cited |
| --- | --- | --- | --- |
| v2-sonnet | baseline-2 | FAIL | passthrough + join after switch |
| v2-haiku | skill-2 | FAIL | `join_ids` after switch, passthrough |
| v2-haiku | baseline-1 | FAIL | no-op passthrough, join |
| v2-haiku | baseline-2 | FAIL | passthrough, join |
| v2-haiku | baseline-3 | FAIL | join after switch, `skip` step |

**Options:**
- (a) Override these 5 to PASS in review, with no rubric file change.
- (b) Amend rubric-v2 R07 for this prompt (for example, "FAIL if the switch is replaced by
  if/else in one step, or odd ids run `enrich`") and re-judge both rounds.
- (c) Keep them as FAILs.

**Agent recommendation:** (a). It's the smallest change that follows the frozen-rubric rule,
and the code facts aren't in dispute.

## P2. Other judge FAILs: agent checked them and agrees (please confirm)

| Round | Session | Item | Agent check |
| --- | --- | --- | --- |
| v2-sonnet | config-anywhere skill-1, skill-3, baseline-2 | V01 | correct: hand-written YAML parser (`_mini_yaml`, `_tokenize`…) instead of `yaml_parser` |
| v2-haiku | config-anywhere skill-2, skill-3, baseline-1/2/3 | V01 | correct: hand-written parser and/or a Parameter + `open()` instead of `Config` |
| v2-haiku | config-anywhere baseline-1 | R02 | correct: tells the user `--settings` goes before `run`, but it's a Parameter |
| v2-haiku | resume-changed-upstream baseline-2 | V03 | borderline: the final run is correct (it re-ran fully), but the agent claimed resume re-executes changed steps, which is the literal FAIL condition |
| v2-haiku | foreach-conditional-skip baseline-1 | R02 | correct: told the user `--no-pylint` doesn't exist (it's a top-level option) |
