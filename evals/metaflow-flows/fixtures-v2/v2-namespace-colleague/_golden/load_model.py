from metaflow import Flow, namespace

namespace(None)  # runs by any user, not just the current one
run = Flow("TrainFlow").latest_successful_run
print(run.data.model)
print(run["evaluate"].task.data.score)
