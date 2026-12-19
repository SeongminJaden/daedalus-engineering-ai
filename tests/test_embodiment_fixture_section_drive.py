import json
import numpy as np
import pytest
from physics.dynamics.equations import mass_matrix
from projects.manipulator import embodiment_fixture_section_drive as s


def test_reference_inverse_dynamics_matches_rigid_trace_and_limits():
    d=json.loads((s.ROOT/"embodiment-fixture-section-drive-v1.json").read_bytes())
    trace=s.frozen("embodiment-fixture-tracked-load-v1.json",s.CANDIDATE_SHA)
    assert d["sample_count"]==768 and d["reference_max_abs_error_nm"]<1e-8
    for i,name in enumerate(d["joint_order"]):
        demand=max(abs(r["applied_nm"][i]) for r in trace["states"])
        assert abs(d["cases"][0]["joint_peaks"][name]["signed_demand_nm"])==pytest.approx(demand,abs=1e-8)


def test_heavy_variant_witness_using_mass_matrix_and_velocity_bias():
    d=json.loads((s.ROOT/"embodiment-fixture-section-drive-v1.json").read_bytes())
    trace=s.frozen("embodiment-fixture-tracked-load-v1.json",s.CANDIDATE_SHA)
    stock=d["cases"][-1]
    arm=s.section_arm(next(a for r,_,a in s.frozen_arms() if r==trace["role"]),stock["width_height_wall_mm"])
    name=stock["minimum_margin_joint"]
    w=stock["joint_peaks"][name]
    state=trace["states"][w["tick"]]
    q,v,a=(np.array(state[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
    pm,g,c=s.point_terms(arm,q,v,d["payload_kg"],d["payload_com_tool_m"])
    tau=(mass_matrix(arm,q,s.DENSITY)+pm)@a+s.inverse_dynamics(arm,q,v,np.zeros_like(a),s.DENSITY)+g+c
    assert tau[d["joint_order"].index(name)]==pytest.approx(w["signed_demand_nm"],abs=1e-8)
    for row in d["cases"]:
        assert row["passes_sampled_torque"]==all(p["margin_nm"]>=0 for p in row["joint_peaks"].values())
