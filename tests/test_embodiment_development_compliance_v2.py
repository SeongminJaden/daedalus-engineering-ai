import copy
import json

import pytest

from projects.manipulator import embodiment_development_compliance_v2 as study


def test_upper_bound_and_unreachable_conditions_retained():
    row = dict(status="feasible", minimum_effective_nm_rad=2.,maximum_effective_nm_rad=None)
    assert study.interval([row,{**row,"maximum_effective_nm_rad":2.}]) == [2.,2.]
    assert study.interval([row,{**row,"minimum_effective_nm_rad":.1,"maximum_effective_nm_rad":1.}]) is None
    assert study.interval([row,{**row,"status":"disjoint_intervals"}]) is None


def test_incompatible_pairs_rejected():
    prior = study.base.ref.frozen(study.PARENT,study.PARENT_SHA)
    half = copy.deepcopy(prior["cases"])
    with pytest.raises(ValueError,match="Incompatible"):
        study.combine(prior,half[::-1])


def test_frozen_zero_and_independent_half_archive_comparison():
    prior = study.base.ref.frozen(study.PARENT,study.PARENT_SHA)
    result = json.loads((study.base.ref.ROOT/"embodiment-development-compliance-v2.json").read_bytes())
    assert result["zero_phase_cases"] == prior["cases"]
    assert result["zero_interval_nm_rad"] == prior["common_effective_interval_nm_rad"]
    for old,new,diff in zip(prior["cases"],result["half_phase_cases"],result["station_comparisons"],strict=True):
        source = study.base.ref.frozen(new["source"],study.SOURCES[new["source"]])
        src, = (r["trial"] for r in source["cases"] if r["assignment"]=="matched" and r["velocity_phase"]==.5)
        assert new["task_sha256"] == old["task_sha256"] == source["task_sha256"]
        assert new["minimum_effective_nm_rad"] == src["support"]["lower_nm_rad"]
        assert new["peaks"]["finite_support"]["displacement_m"] == src["common_support_peaks"]["displacement_m"]["displacement_m"]
        assert diff["half_minus_zero_minimum_nm_rad"] == new["minimum_effective_nm_rad"] - old["minimum_effective_nm_rad"]
        assert [diff["zero_binding_tick"],diff["half_binding_tick"]] == [old["lower_binding_tick"],new["lower_binding_tick"]]
        assert new["boundary_replay"]["minimum_pass"] and new["boundary_replay"]["preceding_float_pass"] is False
    lower = max(r["minimum_effective_nm_rad"] for r in result["half_phase_cases"]+prior["cases"])
    assert result["common_effective_interval_nm_rad"] == [lower,None]
