import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_cartesian_shelf_slowing as shelf


ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-cartesian-shelf-slowing-v1.json"


def test_exact_regeneration_of_entire_shelf_sweep():
    encoded = json.dumps(shelf.study(),indent=2,sort_keys=True,allow_nan=False) + "\n"
    assert encoded.encode() == ARCHIVE.read_bytes()


def test_pinned_controls_deadlines_and_inverse_square_torque_scaling():
    report = json.loads(ARCHIVE.read_bytes())
    parent = shelf.base.retime.policy.segments.load(*shelf.SOURCE)
    assert report["sources"][shelf.SOURCE[0]] == shelf.SOURCE[1]
    assert len(report["cases"]) == 4 and report["multipliers"] == [2,3,4]
    for case, original in zip(report["cases"],parent["cases"],strict=True):
        for key in ("design_sha256","reference_sha256","record_id","task_id","split","policy","retiming"):
            assert case[key] == original[key]
        trials = case["trials"]
        assert trials[0]["runs"] == [r["position_targeted"] for r in original["runs"]]
        torques = []
        for trial in trials:
            dt = trial["segment_s"]
            assert dt == trial["multiplier"] * original["retiming"]["minimum_common_segment_s"]
            samples = trial["prescribed"]["samples"]
            assert [(s["segment"],s["sample"]) for s in samples] == [(i,k) for i in range(2) for k in range(21)]
            torques.append(np.array([s["signed_torque_nm"] for s in samples]))
            assert trial["prescribed"]["peak_abs_nm"] == np.max(np.abs(torques[-1]))
            for run in trial["runs"]:
                assert [s["time_s"] for s in run["sites"]] == [i*dt for i in range(3)]
                assert [c["time_s"] for c in run["commands"]] == shelf.base.command_times(2*dt)
                assert run["passes_all"] == all(s["error_m"]<=.001 for s in run["sites"])
        # At a common normalized pose, velocity and inertia terms scale with 1/T².
        fraction = (1/9 - 1/4)/(1/16 - 1/4)
        np.testing.assert_allclose(torques[1], torques[0] + fraction*(torques[2]-torques[0]), atol=1e-11)
