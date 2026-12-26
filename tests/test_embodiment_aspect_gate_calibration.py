import json
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(previous, 3000))
        from projects.manipulator import embodiment_aspect_gate_calibration
    finally:
        sys.setrecursionlimit(previous)
    return embodiment_aspect_gate_calibration


@pytest.fixture(scope="module")
def report(study):
    path = os.environ.get("ASPECT_GATE_CALIBRATION_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_native_calibration_uses_three_distinct_traces_from_own_release(study, report):
    donor = study.io.pinned(study.calibration.dev.ASPECT)
    rows = report["training"]
    model = report["models"][study.SECTIONS[1]]
    assert [row["axis"] for row in rows] == [0, 1, 2]
    assert len({row["run"]["trace_sha256"] for row in rows}) == 3
    assert study.calibration.fit(rows) == model
    for row in rows:
        for key, value in donor["release"].items():
            assert row["run"]["trace"][0][key] == value
        assert row["run"]["checks"]["completed"]
    for metric, field in study.calibration.METRICS.items():
        residuals = [r["run"][field] - max(s[metric] for s in r["forecast"]["samples"]) for r in rows]
        assert model["body"]["offsets"][metric] == max(0, *residuals)


def test_both_models_on_same_four_archived_outcomes(study, report):
    rail = study.io.pinned(study.RAIL)
    for option in rail["options"]:
        if option["ticks"] != 32:
            continue
        marks = report["trials"][option["section"]]
        assert len(marks) == 2
        for row, parent in zip(marks, option["marks"], strict=True):
            assert all(row[k] == v for k, v in parent.items())
            for section, model in report["models"].items():
                expected = {k: v - model["body"]["offsets"][k] for k, v in parent["forecast_margins"].items()}
                assert row["margins"][section] == expected
                assert row["predictions"][section] == all(v >= 0 for v in expected.values())
    failed, = [r for r in report["trials"][study.SECTIONS[1]] if r["passed"] is False]
    assert failed["labels"]["original"] == "allowed_failed"
    assert all(failed["labels"][s] == "withheld_failed" for s in study.SECTIONS)


def test_unscored_and_changed_model_refusal(study, report):
    row = dict(report["trials"][study.SECTIONS[1]][0], passed=None)
    assert set(study.assess(row, report["models"])["labels"].values()) == {"unscored"}
    assert study.assess(row, {"missing": None})["predictions"]["missing"] is None
    model = dict(report["models"][study.SECTIONS[1]], sha256="changed")
    with pytest.raises(ValueError, match="Changed calibrated gate"):
        study.assess(row, {"invalid": model})
