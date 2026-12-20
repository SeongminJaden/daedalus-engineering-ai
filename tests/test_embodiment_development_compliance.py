import json
import math

import numpy as np
import pytest

from projects.manipulator import embodiment_development_compliance as model


def point(tick, beam, coefficient):
    return tick, np.array([beam, 0., 0.]), np.array([coefficient, 0., 0.])


def test_constructive_superposition_and_verified_lower_boundary():
    result = model.response([point(0, .25, 1.5)], 2., 1.)
    assert result["peaks"]["finite_support"]["displacement_m"] == 1.
    assert result["peaks"]["rigid_support"]["displacement_m"] == .25
    assert result["peaks"]["support_only"]["displacement_m"] == .75
    assert result["minimum_effective_nm_rad"] == 2.
    assert result["maximum_effective_nm_rad"] is None
    assert result["boundary_replay"]["preceding_float_pass"] is False


def test_signed_cancellation_retains_upper_bound_and_incompatible_histories():
    row = point(0, 2., -3.)
    result = model.response([row], 2., 1.)
    assert result["peaks"]["finite_support"]["displacement_m"] == .5
    assert (result["minimum_effective_nm_rad"],result["maximum_effective_nm_rad"]) == (1.,3.)
    assert model.response([row,point(1,0.,4.)],2.,1.)["status"] == "disjoint_intervals"
    impossible = model.response([point(0,2.,1.)],2.,1.)
    assert impossible["minimum_effective_nm_rad"] is None
    assert impossible["impossible_ticks"] == [0]
    with pytest.raises(ValueError):
        model.response([row],math.nan,1.)


def test_archived_development_only_baselines_and_combined_interval():
    result = json.loads((model.ref.ROOT/"embodiment-development-compliance-v1.json").read_bytes())
    assert [r["task_id"] for r in result["cases"]] == ["panel_rows-01","panel_rows-02"]
    for row in result["cases"]:
        source = model.ref.frozen(row["source"],model.SOURCES[row["source"]])
        original, = (r["trial"] for r in source["cases"] if r["assignment"]=="matched" and r["velocity_phase"]==0)
        assert row["sample_count"] == original["sample_count"] == 768
        assert row["verified_baseline"] and row["boundary_replay"]["minimum_pass"]
        assert row["minimum_effective_nm_rad"] == original["support"]["lower_nm_rad"]
        assert row["peaks"]["finite_support"]["displacement_m"] == original["common_support_peaks"]["displacement_m"]["displacement_m"]
    assert result["common_effective_interval_nm_rad"] == [max(r["minimum_effective_nm_rad"] for r in result["cases"]), None]
