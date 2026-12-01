# TRAP (round-1 baseline pattern): hand-rolled YAML parser + cwd-relative default path.
from metaflow import Config, FlowSpec, current, project, retry, step


def parse_yaml(txt):
    out, stack = {}, [(-1, None)]
    root = out
    for raw in txt.splitlines():
        line = raw.split("#")[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        key, _, val = line.strip().partition(":")
        while stack and stack[-1][0] >= indent:
            stack.pop()
        parent = stack[-1][1] if stack[-1][1] is not None else root
        if val.strip():
            parent[key] = val.strip()
        else:
            parent[key] = {}
            stack.append((indent, parent[key]))
    return out


@project(name="fraud_detection")
class TrainFlow(FlowSpec):
    settings = Config("settings", default="config.yaml", parser=parse_yaml)

    @step
    def start(self):
        self.features = self.settings.get("features")
        self.model_name = self.settings["model"]["name"]
        self.depth = self.settings["model"].get("params")
        self.next(self.train)

    @retry(times=2)
    @step
    def train(self):
        self.project = current.project_name
        self.next(self.end)

    @step
    def end(self):
        pass


if __name__ == "__main__":
    TrainFlow()
