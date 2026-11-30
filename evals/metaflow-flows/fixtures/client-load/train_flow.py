from metaflow import FlowSpec, Parameter, step


class TrainFlow(FlowSpec):
    version = Parameter("version", default=1)
    fail = Parameter("fail", default=False, type=bool)

    @step
    def start(self):
        self.model = f"model-v{self.version}"
        self.next(self.evaluate)

    @step
    def evaluate(self):
        if self.fail:
            raise RuntimeError("evaluation crashed")
        self.score = round(0.8 + 0.01 * self.version, 2)
        self.next(self.end)

    @step
    def end(self):
        print(self.model, self.score)


if __name__ == "__main__":
    TrainFlow()
