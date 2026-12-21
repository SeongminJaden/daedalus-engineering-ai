import json
from pathlib import Path
import numpy as np

from projects.manipulator import embodiment_behavior_clone_second_compensation as model


def test_static_solution_and_pinned_evidence():
    j=model.study()
    archive=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-second-compensation-v1.json"
    assert json.loads(archive.read_text())==j
    assert j["reference_tick"]==72 and j["per_axis_integral_cap_rad_s2"]==[3,3,3,3,5,3]
    assert j["inertia_verification_error_kg_m2"]<1e-12 and j["minimum_travel_margin_rad"]>1.8
    for r in j["cases"].values():
        assert r["forward_equilibrium_residual_rad_s2"]<1e-10 and r["inverse_torque_residual_nm"]<1e-12
        assert r["torque_headroom_nm"]>6
        assert r["exceeding_joints"]==["j5_wrist_pitch"]
        assert max(np.abs(r["component_clipped_static_torque_error_nm"]))>1e-6


def test_static_shortfall_and_transient_are_distinct():
    j=model.study()
    for wall,required,last,hits in (("2mm",5.226700970,5.,24),("3mm",-5.132526178,-4.384303536,0)):
        row=j["cases"][wall]
        assert abs(row["required_rad_s2"][4]-required)<1e-8
        assert abs(row["recorded_last_rad_s2"][4]-last)<1e-8
        assert row["recorded_capped_updates_by_joint"]==[0,0,0,0,hits,0]
        assert np.allclose(row["last_minus_required_rad_s2"],np.subtract(row["recorded_last_rad_s2"],row["required_rad_s2"]))
        assert row["prior_status"]=="budget_exhausted" and row["prior_end_ticks"]["combined"] is None
