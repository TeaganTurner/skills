from metaflow import FlowMutator


class retry_all_steps(FlowMutator):
    """Add @retry to every step that doesn't already have one."""

    def init(self, times=3):
        self.times = times

    def mutate(self, mutable_flow):
        for _, mstep in mutable_flow.steps:
            mstep.add_decorator("retry", deco_kwargs={"times": self.times}, duplicates=mstep.IGNORE)
