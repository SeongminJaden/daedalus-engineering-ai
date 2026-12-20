import copy
import json

import pytest

from projects.manipulator import embodiment_development_compliance_v4 as study


def test_incomplete_roster_and_infeasible_support():
    parent = study.base.ref.frozen(study.PARENT,study.PARENT_SHA)
    half = copy.deepcopy(parent["matched"]["half_phase_cases"])
    with pytest.raises(ValueError,match="registered stations"):
        study.combine(parent,half[:1])
    with pytest.raises(ValueError,match="registered stations"):
        study.combine(parent,half[::-1])
    half[0].update(status="no_finite_support_at_sample",minimum_effective_nm_rad=None)
    result=study.combine(parent,half)
    assert result["common_effective_interval_nm_rad"] is None
    assert result["lower_binding_conditions"] == []
    assert result["station_bias_comparisons"][0]["half_minus_zero_bias"]["minimum_nm_rad"] is None


def test_archived_replay_and_independent_four_cell_difference():
    parent=study.base.ref.frozen(study.PARENT,study.PARENT_SHA)
    archive=json.loads((study.base.ref.ROOT/"embodiment-development-compliance-v4.json").read_bytes())
    assert archive["parent"] == parent and archive["condition_count"] == 8
    for i,half in enumerate(archive["torque_only_half_cases"]):
        filename=half["source"]
        source=study.base.ref.frozen(filename,study.base.SOURCES[filename])
        row,=(c for c in source["cases"] if c["assignment"]=="torque_only" and c["velocity_phase"]==.5)
        assert row["torque_wall_mm"] == source["physical_wall_mm"] == 5.96
        assert row["predictor_and_estimator_wall_mm"] == 5.94
        assert half["sample_count"] == 768 and half["verified_baseline"]
        assert half["minimum_effective_nm_rad"] == row["trial"]["support"]["lower_nm_rad"]
        assert half["boundary_replay"]["minimum_pass"] and half["boundary_replay"]["preceding_float_pass"] is False
        comparison=archive["station_bias_comparisons"][i]
        half_effect=half["minimum_effective_nm_rad"]-parent["matched"]["half_phase_cases"][i]["minimum_effective_nm_rad"]
        zero_effect=parent["station_comparisons"][i]["torque_only_minus_matched_minimum_nm_rad"]
        assert comparison["half_minus_zero_bias"]["minimum_nm_rad"] == half_effect-zero_effect
    lower=max(parent["common_effective_interval_nm_rad"][0],*(r["minimum_effective_nm_rad"] for r in archive["torque_only_half_cases"]))
    assert archive["common_effective_interval_nm_rad"] == [lower,None]
    assert archive["lower_binding_conditions"]
