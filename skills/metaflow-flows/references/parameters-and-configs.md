# Parameters and Configs

## Which one?

| Use | When | Changeable after a deployment? |
| --- | --- | --- |
| `Parameter` | Per-run values: CLI flags, UI or event inputs (learning rate, date, dataset name) | yes, per run |
| `Config` | Static settings from a file or JSON, especially values that **configure decorators** (`@resources`, `@retry`, `@pypi`, `@schedule`, `@project`) | no, frozen at run start or deploy |
| artifact (`self.x`) | Anything computed during the run | n/a |
| `IncludeFile` | A small local data file that should be versioned with the run | per run |

Both Parameters and Configs are read-only inside steps. Derive new values into new artifacts.

## Parameter

```python
from metaflow import FlowSpec, JSONType, Parameter, step

class TrainFlow(FlowSpec):
    lr = Parameter("lr", default=0.01, help="Learning rate")          # float (from default)
    epochs = Parameter("epochs", default=10)                          # int
    dataset = Parameter("dataset", required=True, type=str)           # must be passed
    debug = Parameter("debug", default=False, type=bool)              # --debug True / False
    features = Parameter("features", default="a,b", separator=",")    # -> ["a", "b"]
    grid = Parameter("grid", type=JSONType, default='{"depth": [3, 5]}')  # JSON string default
```

```bash
python train.py run --lr 0.1 --dataset sales --grid '{"depth": [2]}'
METAFLOW_RUN_LR=0.1 python train.py run --dataset sales   # env var override
```

- Define Parameters as **class attributes**. Use them as `self.lr` in any step.
- `type` is inferred from `default` (otherwise `str`). Supported types are `str`, `int`,
  `float`, `bool` and `JSONType`.
- `required=True` is ignored when there's a default.
- The CLI name can differ from the attribute name: `max_depth = Parameter("max-depth", ...)`
  is passed as `--max-depth`, and as `max_depth=` through the Runner.
- A Parameter's default can't reference another Parameter. Compute derived values in `start`:
  `self.out_path = f"s3://bucket/{self.dataset}/{current.run_id}"`.
- There's no `choices=`. Validate in `start` and `raise ValueError(...)`.
- **Reserved names** (don't use): `params`, `with`, `tag`, `tags`, `namespace`, `obj`,
  `decospecs`, `run-id`, `run-id-file`, `task-id`, `max-workers`, `max-num-splits`,
  `max-log-size`, `user-namespace`, `runner-attribute-file`.
- A **deploy-time default** is a function `default=lambda ctx: ...` that receives
  `ctx.flow_name`, `ctx.user_name` and `ctx.parameter_name`. It runs once, when the run
  starts or at deploy time. Set `type=` if it doesn't return a `str`.
- Parameter values can't change on `resume`.

## Config

```python
import os
from metaflow import Config, FlowSpec, config_expr, project, resources, retry, step, yaml_parser

HERE = os.path.dirname(os.path.abspath(__file__))

@project(name=config_expr("cfg.project"))                 # flow-level decorator: config_expr
class TrainFlow(FlowSpec):
    cfg = Config("cfg", default=os.path.join(HERE, "config.yaml"), parser=yaml_parser)
    lr = Parameter("lr", default=cfg.lr)                   # Configs resolve before Parameters

    @resources(memory=cfg.train.memory_mb)                 # step decorator: cfg.key directly
    @retry(times=cfg.train.retries)
    @step
    def start(self):
        print(self.cfg.model.name, self.cfg["model"]["depth"])   # dot or [] access
        self.next(self.end)
    ...
```

Ways to set a value (the option goes **before** `run`):

```bash
python train.py --config cfg prod.yaml run
python train.py --config-value cfg '{"lr": 0.1, "train": {"memory_mb": 4096, "retries": 1}}' run
```

- `Config(name, default=<path>)` reads a file, while `default_value=<dict|str|callable>` gives
  an inline value. You can't use both.
- **Parsing**:
  - JSON is the default.
  - For YAML, use `parser=yaml_parser`, which is built in (`from metaflow import yaml_parser`).
  - For TOML, use `parser="tomllib.loads"` (Python 3.11+).
  - Also built in: `requirements_txt_parser`, `pyproject_toml_parser`,
    `conda_environment_yml_parser`.
  - A custom parser is any `str -> dict` function. Use it for pydantic validation, OmegaConf
    and similar.
- The parsed value must be a mapping, unless you pass `plain=True`.
- **Path resolution**: relative paths resolve against the **working directory**, not the flow
  file. Build the path from `__file__` (as above) so the flow runs from any directory.
- **Usage**:
  - In step decorators, use `cfg.key` (no `self`).
  - In flow-level decorators above the class, the name isn't in scope yet, so use
    `config_expr("cfg.key")`.
  - Inside steps, use `self.cfg.key`.
  - You can also unpack: `@environment(vars=cfg.env)` or `@resources(**cfg.res)`.
- Dot access only works for keys that are valid identifiers. For other keys, use
  `self.cfg["my-key"]`.
- Configs are immutable, frozen for the whole run, and **ignored by `resume`** (the original
  values are reused).
- To store part of a config as an artifact, convert it first: `self.params = self.cfg.model.to_dict()`.
- Runner: `Runner("f.py", config_value=[("cfg", {"lr": 0.1})]).run()`.

## Common mistakes

- `self.lr = self.lr * 2`: Parameters are read-only. Write `self.scaled_lr = self.lr * 2` instead.
- `--config ...` placed after `run`: it's a top-level option and must come before the command.
- `@pypi_base(packages=cfg.packages)` above the class gives a NameError. Use
  `config_expr("cfg.packages")`.
- YAML without a parser fails with "not valid JSON". Add `parser=yaml_parser`.
- Writing your own YAML parser because PyYAML isn't installed. `yaml_parser` is built into
  Metaflow (vendored), so use it. Hand-written parsers break on quoting, flow mappings and
  comments.
- Expecting `--<config name> file`, e.g. `--settings other.yaml`. A Config adds no such
  option. The only forms are `--config <name> <file>` and `--config-value <name> '<JSON>'`,
  both before `run`. `--config-value` replaces the whole config.
- Loading a settings file through a `Parameter` holding a path, or with `open()` / `sys.argv`
  at import time. Decorators can't use it, and it isn't versioned as a config.
- Using a Parameter to configure a decorator (`@resources(memory=self.mem)`) is impossible
  because decorators are evaluated before Parameters exist. Use a Config.
