import os

from metaflow import Runner

HERE = os.path.dirname(os.path.abspath(__file__))


def test_featurize_on_last_run_inputs():
    # spin runs only `featurize`, using the artifacts of the latest run as inputs.
    with Runner(os.path.join(HERE, "features_flow.py"), cwd=HERE, show_output=False).spin(
        "featurize", persist=True
    ) as spin:
        features = spin.task["features"].data
    assert [f["id"] for f in features] == [0, 1, 2, 3, 4]
    assert features[1]["x2"] == 2.25
    assert features[4]["x2"] == 36.0
