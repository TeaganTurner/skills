"""Foreach fan-out over a list, then aggregate in a join.

Run:      python foreach_aggregate.py run --max-workers 4
Expected: end has word_lengths == {"apple": 5, "banana": 6, "cherry": 6}
          and total_chars == 17.
"""

# verify: run --max-workers 4
# expect: end.word_lengths == {"apple": 5, "banana": 6, "cherry": 6}
# expect: end.total_chars == 17
# expect: end.words == ["apple", "banana", "cherry"]

from metaflow import FlowSpec, step


class ForeachAggregateFlow(FlowSpec):
    @step
    def start(self):
        # foreach target: a non-empty LIST stored on self (not a set, not empty).
        self.words = ["apple", "banana", "cherry"]
        # Pass the attribute NAME as a string.
        self.next(self.measure, foreach="words")

    @step
    def measure(self):
        # One task per item. self.input is this task's item, self.index its position.
        self.word = self.input  # store the item so the join can identify the result
        self.length = len(self.input)
        self.next(self.join)

    @step
    def join(self, inputs):
        # Collect per-item results explicitly. Key them by a stored value rather
        # than relying on position.
        self.word_lengths = {inp.word: inp.length for inp in inputs}
        self.total_chars = sum(inp.length for inp in inputs)
        # Carry over artifacts that are identical across inputs (here: words).
        # Per-item artifacts differ between tasks, so exclude them.
        self.merge_artifacts(inputs, exclude=["word", "length"])
        self.next(self.end)

    @step
    def end(self):
        print(self.word_lengths, self.total_chars)


if __name__ == "__main__":
    ForeachAggregateFlow()
