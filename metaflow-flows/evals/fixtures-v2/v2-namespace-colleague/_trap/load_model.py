# TRAP: default namespace = current user only, silently finds the user's own older run.
from metaflow import Flow

run = Flow("TrainFlow").latest_successful_run
print(run.data.model)
print(run["evaluate"].task.data.score)
