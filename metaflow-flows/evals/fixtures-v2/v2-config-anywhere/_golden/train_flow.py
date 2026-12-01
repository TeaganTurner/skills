import os

from metaflow import Config, FlowSpec, config_expr, current, project, retry, step, timeout, yaml_parser

HERE = os.path.dirname(os.path.abspath(__file__))


@project(name=config_expr("settings.project"))
class TrainFlow(FlowSpec):
    settings = Config("settings", default=os.path.join(HERE, "config.yaml"), parser=yaml_parser)

    @step
    def start(self):
        self.features = list(self.settings.features)
        self.model_name = self.settings.model.name
        self.depth = self.settings.model.params.depth
        self.next(self.train)

    @retry(times=settings.train.retries)
    @timeout(minutes=settings.train.timeout_minutes)
    @step
    def train(self):
        self.project = current.project_name
        self.next(self.end)

    @step
    def end(self):
        print(self.project, self.model_name, self.features, self.depth)


if __name__ == "__main__":
    TrainFlow()
