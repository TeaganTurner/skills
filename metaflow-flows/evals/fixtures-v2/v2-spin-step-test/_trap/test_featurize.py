# TRAP: re-runs the whole flow (including extract).
import os

from metaflow import Runner

HERE = os.path.dirname(os.path.abspath(__file__))


def test_featurize():
    with Runner(os.path.join(HERE, "features_flow.py"), cwd=HERE, show_output=False).run() as r:
        assert r.status == "successful"
        features = r.run["featurize"].task.data.features
    assert features[1]["x2"] == 2.25
