"""Testing flows with pytest + the Runner API, asserting via the Client API.

Run:      pytest test_flows.py -q        (from this directory)

Rules:
- Never instantiate a FlowSpec subclass in a test. Run the flow FILE with Runner.
- Runner does NOT raise when a step fails. Always assert on status / successful.
- Each flow file must define exactly one FlowSpec subclass.
"""

# verify: pytest

import os

import pytest
from metaflow import Runner

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module")
def foreach_run():
    # cwd controls where the local .metaflow datastore is written.
    with Runner(
        os.path.join(HERE, "foreach_aggregate.py"), cwd=HERE, show_output=False
    ).run(max_workers=2) as running:
        assert running.status == "successful", running.stderr
        return running.run  # a metaflow.Run (Client API object)


def test_foreach_results(foreach_run):
    assert foreach_run.successful
    assert foreach_run.data.total_chars == 17  # Run.data == the end step's artifacts
    # Step-level access: one task per foreach item.
    lengths = sorted(t.data.length for t in foreach_run["measure"])
    assert lengths == [5, 6, 6]


def test_parameters_are_passed():
    # Parameters are passed as keyword arguments, using the CLI name with
    # dashes as underscores.
    with Runner(
        os.path.join(HERE, "linear_flow.py"), cwd=HERE, show_output=False
    ).run(n=4) as running:
        assert running.status == "successful", running.stderr
        assert running.run.data.total == 10


def test_conditional_route():
    with Runner(
        os.path.join(HERE, "conditional_switch.py"), cwd=HERE, show_output=False
    ).run(rows=10) as running:
        assert running.status == "successful", running.stderr
        assert running.run.data.strategy == "in-memory"
        step_names = {s.id for s in running.run}
        assert "small_path" in step_names and "big_path" not in step_names


FAILING_FLOW = '''
from metaflow import FlowSpec, step

class FailingFlow(FlowSpec):
    @step
    def start(self):
        raise ValueError("boom")
        self.next(self.end)

    @step
    def end(self):
        pass

if __name__ == "__main__":
    FailingFlow()
'''


def test_failure_is_reported_not_raised(tmp_path):
    flow_file = tmp_path / "failing_flow.py"
    flow_file.write_text(FAILING_FLOW)
    with Runner(str(flow_file), cwd=str(tmp_path), show_output=False).run() as running:
        # No exception was raised: inspect the status instead.
        assert running.status == "failed"
        assert not running.run.successful
        assert "boom" in running.run["start"].task.stderr
