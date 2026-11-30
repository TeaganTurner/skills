import time

from metaflow import FlowSpec, Parameter, step


class FeaturesFlow(FlowSpec):
    n = Parameter("n", default=5)

    @step
    def start(self):
        self.next(self.extract)

    @step
    def extract(self):
        raise RuntimeError("extract is broken (grader mutant)")
        self.rows = [{"id": i, "x": i * 1.5} for i in range(self.n)]
        self.next(self.featurize)

    @step
    def featurize(self):
        self.features = [{"id": r["id"], "x2": r["x"] ** 2} for r in self.rows]
        self.next(self.end)

    @step
    def end(self):
        print(len(self.features), "features")


if __name__ == "__main__":
    FeaturesFlow()
