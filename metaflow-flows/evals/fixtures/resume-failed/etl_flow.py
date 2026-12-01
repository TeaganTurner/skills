from metaflow import FlowSpec, step


class ETLFlow(FlowSpec):
    @step
    def start(self):
        self.next(self.extract)

    @step
    def extract(self):
        # Pretend this takes an hour.
        self.batches = [[4, 8, 15], [], [16, 23, 42]]
        self.next(self.transform)

    @step
    def transform(self):
        self.means = [sum(b) / len(b) for b in self.batches]
        self.next(self.load)

    @step
    def load(self):
        self.loaded = len(self.means)
        self.next(self.end)

    @step
    def end(self):
        print("loaded", self.loaded)


if __name__ == "__main__":
    ETLFlow()
