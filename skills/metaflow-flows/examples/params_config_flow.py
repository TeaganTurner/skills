"""Parameters vs Config: CLI values per run, and a static config file that also
configures decorators.

Run:      python params_config_flow.py run --epochs 5 --tags-list a,b
Override config (option goes BEFORE `run`):
          python params_config_flow.py --config cfg other.yaml run
          python params_config_flow.py --config-value cfg '{"model": {"name": "x", "alpha": 1}, ...}' run
Expected: epochs == 5 (CLI wins over the config-derived default), model_name == "ridge".
"""

# verify: run --epochs 5 --tags-list a,b --settings '{"lr": 0.1}'
# expect: end.epochs == 5
# expect: end.model_name == "ridge"
# expect: end.alpha == 0.5
# expect: end.tags_list == ["a", "b"]
# expect: end.settings == {"lr": 0.1}
# expect: end.cfg["training"]["retries"] == 2

import os

from metaflow import (
    Config,
    FlowSpec,
    JSONType,
    Parameter,
    retry,
    step,
    timeout,
    yaml_parser,
)

HERE = os.path.dirname(os.path.abspath(__file__))


class ParamsConfigFlow(FlowSpec):
    # Config: read once when the run (or deployment) starts. Static, read-only.
    # A relative default path resolves against the CWD, so anchor it to this file.
    # YAML parsing is built in (yaml_parser). JSON is the default without a parser.
    cfg = Config(
        "cfg", default=os.path.join(HERE, "params_config.yaml"), parser=yaml_parser
    )

    # Parameters: per-run values from the CLI. Configs are resolved first, so a
    # Config value can serve as a Parameter default.
    epochs = Parameter("epochs", default=cfg.default_epochs, help="Training epochs")
    # separator= turns a string parameter into a list.
    tags_list = Parameter("tags-list", default="x", separator=",")
    # Structured values: JSONType. Note the default is a JSON *string*.
    settings = Parameter("settings", type=JSONType, default='{"lr": 0.01}')

    @step
    def start(self):
        # Derive new values in steps. Parameters are read-only (self.epochs = ... fails).
        self.model_name = self.cfg.model.name  # dot or ["key"] access
        self.alpha = self.cfg["model"]["alpha"]
        self.next(self.train)

    # In decorators, use the class-level config directly (no `self`).
    @retry(times=cfg.training.retries)
    @timeout(minutes=cfg.training.timeout_minutes)
    @step
    def train(self):
        print(f"training {self.model_name} alpha={self.alpha} for {self.epochs} epochs")
        print("lr:", self.settings["lr"], "tags:", self.tags_list)
        self.next(self.end)

    @step
    def end(self):
        pass


if __name__ == "__main__":
    ParamsConfigFlow()
