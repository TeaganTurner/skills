from metaflow import FlowSpec, step


class ETLFlow(FlowSpec):
    @step
    def start(self):
        self.next(self.extract)

    @step
    def extract(self):
        # Pretend this takes an hour.
        raw = [[4, 8, 15], [16, 23], [42, 7], [1, 2, 3]]
        self.batches = raw[:-1]
        self.next(self.transform)

    @step
    def transform(self):
        self.means = [round(sum(b) / len(b), "2") for b in self.batches]
        self.next(self.load)

    @step
    def load(self):
        self.total_batches = len(self.means)
        self.grand_total = sum(sum(b) for b in self.batches)
        self.next(self.end)

    @step
    def end(self):
        print("loaded", self.total_batches, "batches, total", self.grand_total)


if __name__ == "__main__":
    ETLFlow()
