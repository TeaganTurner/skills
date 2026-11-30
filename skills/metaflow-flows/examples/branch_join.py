"""Static branch and join, with merge_artifacts.

Run:      python branch_join.py run
Expected: end has mean == 2.5, maximum == 4, source == "demo", and the
          conflicting artifact `model_name` ("max+mean") resolved explicitly in the join.
"""

# verify: run
# expect: end.mean == 2.5
# expect: end.maximum == 4
# expect: end.source == "demo"
# expect: end.model_name == "max+mean"

from metaflow import FlowSpec, step


class BranchJoinFlow(FlowSpec):
    @step
    def start(self):
        self.data = [1, 2, 3, 4]
        self.source = "demo"
        # Static split: both steps run in parallel.
        self.next(self.compute_mean, self.compute_max)

    @step
    def compute_mean(self):
        self.mean = sum(self.data) / len(self.data)
        self.model_name = "mean"  # same name set differently on each branch
        self.next(self.join)

    @step
    def compute_max(self):
        self.maximum = max(self.data)
        self.model_name = "max"
        self.next(self.join)

    @step
    def join(self, inputs):
        # A join step starts with an EMPTY self: nothing carries over automatically.
        # Access a specific branch by step name:
        print("mean branch saw", inputs.compute_mean.data)
        # 1. Resolve conflicting artifacts yourself FIRST. The order of `inputs` is
        #    not guaranteed, so don't depend on it (sorted() here).
        self.model_name = "+".join(sorted(inp.model_name for inp in inputs))
        # 2. ...then merge the rest (data, source, mean, maximum). Names already set
        #    on self are skipped, so model_name doesn't raise a conflict.
        self.merge_artifacts(inputs)
        self.next(self.end)

    @step
    def end(self):
        print(self.model_name, self.mean, self.maximum, self.source)


if __name__ == "__main__":
    BranchJoinFlow()
