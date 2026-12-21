import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_gain as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-gain-v1.json").read_text())


def test_arrival_and_active_integral():
    j=archive()
    src=model.hold.fb.dynamics.load(*model.SOURCE)
    caps=np.array([3,3,3,3,5.3,3])
    for name,r in j["cases"].items():
        old=src["cases"][name]
        assert r["carried_integral_rad_s2"]==old["frozen_integral_rad_s2"]
        for k in ("q_rad","v_rad_s"):
            assert r["initial_state"][k]==old["arrival"][k]==r["poses"][0][k]
        feedback=np.array(r["carried_integral_rad_s2"])
        for p,c in zip(r["poses"][:-1],r["commands"],strict=True):
            feedback=np.clip(feedback+1.25*(np.array(src["target_q_rad"])-p["q_rad"]),-caps,caps)
            np.testing.assert_allclose(c["integral_rad_s2"],feedback,rtol=0,atol=1e-13)
        assert r["final_integral_rad_s2"]==r["commands"][-1]["integral_rad_s2"]


def test_fresh_dwell_and_evidence():
    for r in archive()["cases"].values():
        first=dict(kinematic=None,command=None,combined=None)
        for end in range(12,len(r["poses"])):
            motion=all(p["position_error_m"]<=.0005 and p["tcp_speed_m_s"]<=.001 for p in r["poses"][end-12:end+1])
            command=all(max(abs(np.array(c["channel_residual_nm"])))<=.001 for c in r["commands"][end-12:end])
            for k,ok in (("kinematic",motion),("command",command),("combined",motion and command)):
                if ok and first[k] is None:
                    first[k]=end
        assert first==r["first_end_ticks"]
        assert r["min_joint_travel_margin_rad"]>0 and r["clearance"]["observed_sampled_pass"]
        assert r["clipped_updates"]==0 and r["failure"] is None
        assert r["release_eligible"]==(first["combined"] is not None)
        if not r["release_eligible"]:
            assert len(r["commands"])==72 and r["release_state"] is None
            assert r["final_state"]["q_rad"]==r["poses"][-1]["q_rad"]

def test_paired_baseline_and_release():
    j=archive()
    base=model.hold.fb.dynamics.load(*model.BASELINE)
    assert j["updated_gain_s3"]==60. and j["baseline_gain_s3"]==48.
    for name,r in j["cases"].items():
        prev=base["cases"][name]
        assert r["initial_state"]==prev["initial_state"]
        assert r["carried_integral_rad_s2"]==prev["carried_integral_rad_s2"]
        assert j["comparisons"][name]["baseline_status"]==prev["status"]
        if r["release_eligible"]:
            assert r["release_state"]==r["final_state"]
