# Remote compute and production (brief)

This skill focuses on authoring flows and running them locally. This page shows only how a
locally working flow moves to the cloud. All of it requires a deployed Metaflow stack
(Kubernetes or AWS Batch, plus a metadata service and an object store) or Outerbounds. None
of it has any effect in a plain local setup. Check `metaflow configure` / your
platform docs before using these.

## Run steps on cloud compute

```bash
python flow.py run --with kubernetes                 # every step on Kubernetes
python flow.py run --with batch                      # every step on AWS Batch
python flow.py run --with kubernetes:cpu=4,memory=16000,image=python:3.11
```

```python
@resources(cpu=4, memory=16000, gpu=1)  # portable: used when the step runs remotely
@step
def train(self): ...

@kubernetes(gpu=1, image="my-registry/train:1.0")   # hard-coded: ALWAYS remote
@step
def train_gpu(self): ...
```

- Prefer `@resources` combined with `--with kubernetes`, so the same file still runs
  locally.
- Remote steps get only the code package: `.py` files under the flow's directory, plus
  `--package-suffixes`. They also get only the declared `@pypi`/`@conda` packages, or
  whatever is in the container image.
- Default limits: a 5-day timeout on Kubernetes, and `@resources` memory in MB.

## Deploy to a production scheduler

```bash
python flow.py argo-workflows create                 # deploy (Argo Workflows)
python flow.py argo-workflows trigger --lr 0.1       # start a production run
python flow.py step-functions create                 # AWS Step Functions
```

```python
from metaflow import Deployer
deployed = Deployer("flow.py").argo_workflows().create()
triggered = deployed.trigger(lr=0.1)
run = triggered.wait_for_run()                       # .run is None until it starts
```

- Configs and deploy-time Parameter defaults are frozen when you run `create`. After that,
  only Parameters can change per run.
- Conditionals and recursion are supported on Argo, but **not** on Step Functions,
  Airflow or Kubeflow.
- Deployed runs execute in a production namespace. Read their results with
  `namespace("production:...")` or `namespace(None)`.

## Scheduling and triggering (flow-level, deployed flows only)

```python
@schedule(daily=True)                 # or hourly=True, weekly=True, cron="0 6 * * *"
@trigger(event="data_updated")        # external event (Argo Events)
@trigger_on_finish(flow="TrainFlow")  # run after TrainFlow finishes
@project(name="fraud")                # isolate deployments: --branch / --production
class ScoreFlow(FlowSpec): ...
```

- None of these do anything on a local `run`. They take effect only after deployment.
- In a `@trigger_on_finish` flow, read the upstream run with `current.trigger.run.data.model`.
  To test it locally, pass the upstream run explicitly:
  `python score.py run --trigger TrainFlow/1712345678`.
- In a `@project` flow, `current.project_name`, `current.branch_name` and
  `current.is_production` are available.
- To set flow-level decorators from a Config, use `config_expr`:
  `@schedule(cron=config_expr("cfg.cron"))`.
