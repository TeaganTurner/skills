"""Settings from a YAML config file: the pattern shown in SKILL.md, verbatim.

Run:      python config_file_flow.py run                          (works from any directory)
Switch:   python config_file_flow.py --config cfg other.yaml run
Expected: the default run loads config.yaml; the verifier then switches to config_file_alt.yaml
          and checks model_name == "lasso" in that (latest) run.
"""

# verify: run
# verify-cmd: --config cfg config_file_alt.yaml run
# expect: end.model_name == "lasso"

import os
from metaflow import Config, FlowSpec, config_expr, project, retry, step, timeout, yaml_parser

HERE = os.path.dirname(os.path.abspath(__file__))   # relative paths resolve against the cwd


@project(name=config_expr("cfg.project"))     # flow-level decorator: config_expr("...")
class ConfigFileFlow(FlowSpec):
    # yaml_parser is built into Metaflow (vendored YAML). Do NOT hand-write a parser.
    cfg = Config("cfg", default=os.path.join(HERE, "config.yaml"), parser=yaml_parser)

    @retry(times=cfg.train.retries)            # step decorator: the class attribute, no self
    @timeout(minutes=cfg.train.timeout_minutes)
    @step
    def start(self):
        self.model_name = self.cfg.model.name  # in steps: self.cfg.<key>
        self.next(self.end)

    @step
    def end(self):
        pass


if __name__ == "__main__":
    ConfigFileFlow()
