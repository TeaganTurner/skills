"""Minimal linear flow: Parameters, artifacts, and `current`.

Run:      python linear_flow.py run --n 5
Inspect:  python linear_flow.py show
Expected: end step has total == 15 (sum of 1..5)
"""

# verify: run --n 5
# expect: end.total == 15
# expect: end.n == 5

from metaflow import FlowSpec, Parameter, current, step


class LinearFlow(FlowSpec):
    # Parameters are class attributes. Type is inferred from the default (int here).
    n = Parameter("n", default=3, help="Sum the integers 1..n")

    @step
    def start(self):
        # Anything assigned to self becomes a persisted, versioned artifact.
        self.numbers = list(range(1, self.n + 1))
        print(f"run {current.run_id}: summing {self.numbers}")
        self.next(self.compute)  # self.next is always the LAST statement

    @step
    def compute(self):
        self.total = sum(self.numbers)  # artifacts from earlier steps are available
        self.next(self.end)

    @step
    def end(self):
        # The end step has no self.next().
        print("total:", self.total)


if __name__ == "__main__":
    LinearFlow()
