"""Nested foreach (grid search): datasets x models, one join per level.

Run:      python nested_foreach.py run
Expected: end has 4 scores, best == ("large", "deep") with score 1000.
"""

# verify: run
# expect: end.best == ("large", "deep")
# expect: len(end.scores) == 4
# expect: end.scores[("small", "linear")] == 10

from metaflow import FlowSpec, step

SIZES = {"small": 10, "large": 100}
MULTIPLIERS = {"linear": 1, "deep": 10}


class NestedForeachFlow(FlowSpec):
    @step
    def start(self):
        self.datasets = ["small", "large"]
        self.next(self.per_dataset, foreach="datasets")  # outer split

    @step
    def per_dataset(self):
        self.dataset = self.input
        self.models = ["linear", "deep"]
        self.next(self.train, foreach="models")  # inner split

    @step
    def train(self):
        self.model = self.input
        # foreach_stack() is a METHOD: one (index, num_splits, value) per level.
        (outer_idx, _, outer_val), (inner_idx, _, inner_val) = self.foreach_stack()
        assert (outer_val, inner_val) == (self.dataset, self.model)
        self.score = SIZES[self.dataset] * MULTIPLIERS[self.model]
        self.next(self.join_models)

    @step
    def join_models(self, inputs):
        # Inner join: closes the inner foreach. One task per dataset reaches here.
        self.dataset_scores = {(i.dataset, i.model): i.score for i in inputs}
        self.next(self.join_datasets)  # a join may go straight into another join

    @step
    def join_datasets(self, inputs):
        # Outer join: closes the outer foreach.
        self.scores = {}
        for inp in inputs:
            self.scores.update(inp.dataset_scores)
        self.best = max(self.scores, key=self.scores.get)
        self.next(self.end)

    @step
    def end(self):
        print("best:", self.best, self.scores[self.best])


if __name__ == "__main__":
    NestedForeachFlow()
