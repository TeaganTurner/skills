"""Reusable behavior: a custom step decorator and a flow mutator (Metaflow 2.16+).

- @user_step_decorator: wrap a step with code before/after it (timing, logging, setup).
- FlowMutator: change the flow's decorators at startup, e.g. add @retry to every step.

Run:      python custom_decorators.py run
          python custom_decorators.py run --with custom_decorators.timed   (apply to all steps)
Expected: start and end record their durations. `start` fails once and succeeds on
          its retry, which exists only because the mutator added @retry(times=1).
"""

# verify: run
# expect: "start" in end.timings and "end" in end.timings
# expect: end.attempts == 2

import time

from metaflow import FlowMutator, FlowSpec, current, step, user_step_decorator


@user_step_decorator
def timed(step_name, flow, inputs=None, attributes=None):
    # Code before `yield` runs before the step body. `flow` is the step's `self`.
    t0 = time.time()
    yield  # the step body runs here (yield exactly once)
    # Code after `yield` runs only if the step succeeded, before artifacts are saved,
    # so it can set artifacts on `flow`.
    timings = dict(getattr(flow, "timings", {}))
    timings[step_name] = round(time.time() - t0, 3)
    flow.timings = timings


class retry_everywhere(FlowMutator):
    # Use init(), not __init__, for mutator arguments.
    def init(self, times=1):
        self.times = times

    def mutate(self, mutable_flow):
        for name, mstep in mutable_flow.steps:
            # IGNORE: keep an explicit @retry if the step already has one.
            mstep.add_decorator(
                "retry", deco_kwargs={"times": self.times}, duplicates=mstep.IGNORE
            )


@retry_everywhere(times=1)  # flow mutators go above the class
class CustomDecoratorsFlow(FlowSpec):
    @timed  # custom step decorators go above @step, like built-in ones
    @step
    def start(self):
        time.sleep(0.1)
        # Fails on the first attempt. Succeeds only because the mutator added @retry.
        if current.retry_count == 0:
            raise RuntimeError("transient failure")
        self.attempts = current.retry_count + 1
        self.next(self.end)

    @timed
    @step
    def end(self):
        print("timings:", self.timings, "start attempts:", self.attempts)


if __name__ == "__main__":
    CustomDecoratorsFlow()
