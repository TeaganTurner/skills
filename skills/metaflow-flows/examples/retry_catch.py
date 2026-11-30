"""Failure handling in a foreach: @retry transient errors, @catch permanent ones,
and handle the failures downstream instead of failing the run.

Run:      python retry_catch.py run
Expected: run succeeds; "bad" item is reported as failed, others processed.
"""

# verify: run
# expect: end.succeeded == {"a": "A", "c": "C"}
# expect: end.failed == ["bad"]

from metaflow import FlowSpec, catch, current, retry, step


class RetryCatchFlow(FlowSpec):
    @step
    def start(self):
        self.items = ["a", "bad", "c"]
        # No @catch on THIS step: @catch is not allowed on a foreach-split step.
        self.next(self.process, foreach="items")

    # Decorator order: @catch above @retry above @step (all above @step).
    # @retry re-runs the task. @catch runs after retries are exhausted.
    @catch(var="error")
    @retry(times=2, minutes_between_retries=0)
    @step
    def process(self):
        self.item = self.input
        if self.item == "a" and current.retry_count == 0:
            raise ConnectionError("transient failure, retry will fix it")
        if self.item == "bad":
            raise ValueError("permanent failure, @catch records it")
        self.result = self.item.upper()
        self.next(self.join)

    @step
    def join(self, inputs):
        # When @catch caught an exception, `error` is set and happy-path artifacts
        # (like `result`) are MISSING on that input, so check before accessing.
        self.succeeded = {i.item: i.result for i in inputs if not i.error}
        self.failed = [i.item for i in inputs if i.error]
        for i in inputs:
            if i.error:
                print(f"{i.item} failed: {i.error}")
        self.next(self.end)

    @step
    def end(self):
        print("ok:", self.succeeded, "failed:", self.failed)


if __name__ == "__main__":
    RetryCatchFlow()
