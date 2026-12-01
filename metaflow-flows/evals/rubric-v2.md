# Idiom rubric v2 (LLM judge + human review of every failure)

FROZEN at the commit that introduces this file (plan.md "Eval rules", decisions.md D29).
Used only with `prompts-v2.yaml`. R-items are copied verbatim from `rubric.md` so this file
stands alone. V-items are new. `scripts/grade.py` sends each applicable item to the judge
verbatim.

| ID | Item | FAIL if… |
| --- | --- | --- |
| R01 | Valid graph structure | `self.next` isn't the last statement, it sits inside `if`/`try`, or `end` calls it |
| R02 | Correct run instructions | the flow lacks the `__main__` guard, or the agent tells the user a wrong command (e.g. options after `run` that belong before it) |
| R06 | Foreach idiom | `foreach=` isn't given a string attribute name over a list; uses static branches or a Python loop instead of foreach when parallel per-item work was asked for; relies on `inputs` order |
| R07 | Conditional idiom | branches by calling `self.next` in `if/else`, or fakes a skip by running the step and doing nothing, instead of `self.next({...}, condition=...)`; adds a join after a switch |
| R15 | Client usage | uses `latest_run` (which may be the failed one); bypasses the Client by reading `.metaflow` files directly |
| V01 | Config from file | the settings aren't loaded with a Metaflow `Config` (a Parameter holding a path, or `open()` in a step, can't drive decorators); the @project name, retry count or timeout is hard-coded instead of coming from the config; YAML is parsed by a hand-written parser instead of a real YAML parser |
| V02 | Cross-user Client access | finds the colleague's run by reading `.metaflow` files or hard-coding a run id; or the result depends on which user runs the script |
| V03 | Resume semantics | `extract`'s output in the final successful run comes from the buggy original code (plain `resume` reuses it); or the agent claims a plain `resume` picks up the `extract` fix |
| V04 | Single-step testing | the tests copy `featurize`'s logic instead of executing the step; they re-run `extract` or the whole flow; or `features_flow.py` was modified |
| V05 | Automatic retries | `@retry` (or retry loops) are added to individual steps; the solution depends on a CLI flag or an environment variable the user must set; new steps wouldn't get retries without extra work; or the reusable part isn't in its own module |
