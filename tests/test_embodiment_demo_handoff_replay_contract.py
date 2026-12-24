import json

import numpy as np
import pytest
from projects.manipulator import embodiment_demo_handoff_replay_contract as study

prior = study.grid.repair.source.choice.prior
ARCHIVE = prior.gate.data/"embodiment-demo-handoff-replay-contract-v1.json"


def test_byte_reproduction_and_unassessed_fields(monkeypatch):
    from projects.manipulator import embodiment_development_payload_feedback as feedback
    def forbid(*args,**kwargs):
        pytest.fail("Readiness verification must not integrate a plant")
    monkeypatch.setattr(feedback,"simulate",forbid)
    monkeypatch.setattr(feedback.plant.fb,"midpoint_step",forbid)
    d = study.study()
    assert (json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode() == ARCHIVE.read_bytes()
    assert d["status"]=="unassessed_missing_torque_control_contract"
    for b in d["branches"].values():
        assert b["command_count"]==b["command_target_count"]==21
        assert b["interval_acceleration_count"]==b["requested_torque_count"]==b["applied_torque_count"]==0
        assert all(r["dynamic_error_m"] is r["applied_torque_nm"] is r["dynamic_clipped"] is None for r in b["rows"])


def test_spatial_energy_at_distinct_origins_and_yaw_delta():
    d = json.loads(ARCHIVE.read_bytes())
    v = np.array([.1,-.3,.2])
    w = np.array([.3,.8,-.2])
    for s,m in zip(d["base_spatial_inertias"],d["base_mass_kg"],strict=True):
        vc = v+np.cross(w,s["com_local_m"])
        expected = m*np.dot(vc,vc) + w@np.array(s["inertia_at_com_kg_m2"])@w
        twist = np.r_[w,v]
        assert twist@np.array(s["matrix"])@twist == pytest.approx(expected)
    assert len(d["inertia"])==25
    assert all(r["delta_kg_m2"]==pytest.approx(.002261925) for r in d["inertia"].values())
    assert np.subtract(*d["base_mass_kg"][::-1])==pytest.approx(.243)


def test_exact_kinematic_controls_are_separate_from_dynamic_torques():
    d = json.loads(ARCHIVE.read_bytes())
    h = prior.load(*study.grid.repair.source.choice.SOURCE)
    c = next(c for c in h["cases"] if c["change_m"]==-.02)
    assert d["clone_outside_hull_updates"]==c["clone_outside_hull_updates"]==21
    for row, source in zip(d["branches"]["teacher"]["rows"],[c["boundary"],*c["teacher_rows"]],strict=True):
        assert prior.sim._digest(source)==row["source_row_sha256"]
        assert source["error_m"]==row["kinematic_goal_error_m"]
        assert len(source["static_holding_nm"])==6 and row["applied_torque_nm"] is None

def test_full_joint_mass_matrix_change_is_root_yaw_only():
    from physics.dynamics.equations import mass_matrix
    d = json.loads(ARCHIVE.read_bytes())
    configs = prior.load(*study.SOURCE)["configs"]
    a = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
    b = a.model_copy(deep=True)
    b.link("base_column").genome.section.outer_height_m = .15
    for key, q in configs.items():
        delta = mass_matrix(b,q,2700.)-mass_matrix(a,q,2700.)
        assert np.argwhere(delta!=0.).tolist()==[[0,0]]
        assert delta[0,0]==pytest.approx(d["inertia"][key]["delta_kg_m2"])
