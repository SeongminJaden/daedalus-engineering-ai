import copy
import json

import pytest

from projects.manipulator import embodiment_development_compliance_v3 as study


def test_paired_comparison_rejects_swapped_stations_and_retains_failures():
    parent = study.previous.base.ref.frozen(study.PARENT,study.PARENT_SHA)
    rows = copy.deepcopy(parent["zero_phase_cases"])
    with pytest.raises(ValueError,match="Incompatible"):
        study.combine(parent,rows[::-1])
    rows[0].update(status="no_finite_support_at_sample",minimum_effective_nm_rad=None)
    result = study.combine(parent,rows)
    assert result["common_effective_interval_nm_rad"] is None
    assert result["station_comparisons"][0]["torque_only_minus_matched_minimum_nm_rad"] is None


def test_archive_registered_models_sources_and_replay():
    base = study.previous.base
    parent = base.ref.frozen(study.PARENT,study.PARENT_SHA)
    result = json.loads((base.ref.ROOT/"embodiment-development-compliance-v3.json").read_bytes())
    assert result["matched"] == parent
    assert result["model_walls_mm"] == dict(physical=5.96,torque=5.96,predictor=5.94,estimator=5.94)
    for matched,new,pair in zip(parent["zero_phase_cases"],result["torque_only_cases"],result["station_comparisons"],strict=True):
        source = base.ref.frozen(new["source"],study.previous.SOURCES[new["source"]])
        c, = (c for c in source["cases"] if c["assignment"]=="torque_only" and c["velocity_phase"]==0.)
        assert c["torque_wall_mm"] == source["physical_wall_mm"] == 5.96
        assert c["predictor_and_estimator_wall_mm"] == 5.94
        assert new["verified_baseline"] and new["sample_count"] == c["trial"]["sample_count"] == 768
        assert new["boundary_replay"]["minimum_pass"] and new["boundary_replay"]["preceding_float_pass"] is False
        assert new["minimum_effective_nm_rad"] == c["trial"]["support"]["lower_nm_rad"]
        assert new["peaks"]["finite_support"]["displacement_m"] == c["trial"]["common_support_peaks"]["displacement_m"]["displacement_m"]
        assert pair["torque_only_minus_matched_minimum_nm_rad"] == new["minimum_effective_nm_rad"]-matched["minimum_effective_nm_rad"]
    rows = parent["half_phase_cases"]+parent["zero_phase_cases"]+result["torque_only_cases"]
    assert result["common_effective_interval_nm_rad"] == study.previous.interval(rows)
