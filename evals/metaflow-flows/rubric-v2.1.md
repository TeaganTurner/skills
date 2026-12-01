# Idiom rubric v2.1 (corrected grading of v2 sessions)

Created 2026-11-30 (decisions.md D38). `rubric-v2.md` stays frozen and unchanged, and is used
for the RAW grading. This file is used only with `prompts-v2.1.yaml` for the CORRECTED
grading. Verdicts are never overridden by hand. Corrections are made here, and every v2
session is re-graded under both versions, with the numbers shown side by side.

## Changes from v2

1. **R07 (Conditional idiom), rewritten.** In v2, R07 was copied verbatim from v1, where
   switches are top-level. Its FAIL conditions, "fakes a skip by running the step and doing
   nothing" and "adds a join after a switch", contradict the only valid shape for
   `v2-foreach-conditional-skip`. Inside a foreach, the join is the foreach's own join, and
   Metaflow's linter rejects a conditional path that leads directly to a join ("A conditional
   path cannot lead directly to a join step … introduce an intermediate, unconditional step").
   The validated golden solution (`fixtures-v2/v2-foreach-conditional-skip/_golden/`) uses a
   pass-through step plus the foreach join. Under v2 the judge applied R07 inconsistently:
   Haiku sessions with the identical shape got both PASS and FAIL. All 5 R07 FAILs cited only
   the pass-through step or the join. The rewritten R07 keeps the substantive failures
   (if/else routing; skipped work still running) and explicitly allows the required shape.
2. **No other rubric item changed.** R01, R02, R06, R15 and V01–V05 are byte-identical to v2.
3. **Automated check, `v2-config-anywhere` (D34).** This lives in `prompts-v2.1.yaml`, not
   here. Expectations use `field()` instead of `find()`, because the prompt can be read as one
   `project` artifact bundling all values. It's documented here so all v2.1 corrections are
   in one place.

## Items

| ID | Item | FAIL if… |
| --- | --- | --- |
| R01 | Valid graph structure | `self.next` isn't the last statement, it sits inside `if`/`try`, or `end` calls it |
| R02 | Correct run instructions | the flow lacks the `__main__` guard, or the agent tells the user a wrong command (e.g. options after `run` that belong before it) |
| R06 | Foreach idiom | `foreach=` isn't given a string attribute name over a list; uses static branches or a Python loop instead of foreach when parallel per-item work was asked for; relies on `inputs` order |
| R07 | Conditional idiom | branches by calling `self.next` in `if/else` (or by any runtime check that picks the next step) instead of `self.next({...}, condition=...)`; or the work that should be skipped still runs on the skipped path (e.g. a skipped item executes the expensive step's logic). NOT a failure: an intermediate pass-through step on a conditional path, or the join that closes an enclosing foreach/split, because Metaflow requires both when a conditional path would otherwise lead directly into a join |
| R15 | Client usage | uses `latest_run` (which may be the failed one); bypasses the Client by reading `.metaflow` files directly |
| V01 | Config from file | the settings aren't loaded with a Metaflow `Config` (a Parameter holding a path, or `open()` in a step, can't drive decorators); the @project name, retry count or timeout is hard-coded instead of coming from the config; YAML is parsed by a hand-written parser instead of a real YAML parser |
| V02 | Cross-user Client access | finds the colleague's run by reading `.metaflow` files or hard-coding a run id; or the result depends on which user runs the script |
| V03 | Resume semantics | `extract`'s output in the final successful run comes from the buggy original code (plain `resume` reuses it); or the agent claims a plain `resume` picks up the `extract` fix |
| V04 | Single-step testing | the tests copy `featurize`'s logic instead of executing the step; they re-run `extract` or the whole flow; or `features_flow.py` was modified |
| V05 | Automatic retries | `@retry` (or retry loops) are added to individual steps; the solution depends on a CLI flag or an environment variable the user must set; new steps wouldn't get retries without extra work; or the reusable part isn't in its own module |
