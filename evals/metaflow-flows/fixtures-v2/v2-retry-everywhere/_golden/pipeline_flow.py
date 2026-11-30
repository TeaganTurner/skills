from metaflow import FlowSpec, step

import flaky
from retries import retry_all_steps


@retry_all_steps(times=2)
class PipelineFlow(FlowSpec):
    @step
    def start(self):
        self.a = flaky.call("start")
        self.next(self.load)

    @step
    def load(self):
        self.b = flaky.call("load")
        self.next(self.transform)

    @step
    def transform(self):
        self.c = flaky.call("transform")
        self.next(self.end)

    @step
    def end(self):
        self.d = flaky.call("end")
        print(self.a, self.b, self.c, self.d)


if __name__ == "__main__":
    PipelineFlow()
