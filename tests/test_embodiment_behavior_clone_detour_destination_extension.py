import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_destination_extension as model


def test_reproduce_paired_record_and_state_continuity():
    j=model.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-destination-extension-v1.json"
    assert json.loads(path.read_text())==j
    base=model.hold.fb.dynamics.load(*model.SOURCE)
    thin,old=base["cases"]["2mm"],base["cases"]["3mm"]
    assert j["reused_2mm"]==dict(release_tick=55,release_state=thin["release_state"],elapsed_detour_s=165/48)
    r=j["extended_3mm"]
    assert r["initial_state"]==old["final_state"]
    assert r["carried_integral_rad_s2"]==old["final_integral_rad_s2"]
    assert r["original_status"]=="budget_exhausted" and r["original_end_ticks"]["combined"] is None
    leg=model.hold.fb.dynamics.load(*model.preceding.SOURCE)
    caps=np.array([3,3,3,3,5.3,3])
    acc=np.clip(np.array(old["final_integral_rad_s2"])+(np.array(leg["target_q_rad"])-old["final_state"]["q_rad"]),-caps,caps)
    np.testing.assert_allclose(r["commands"][0]["integral_rad_s2"],acc,rtol=0,atol=1e-13)


def test_cross_deadline_window_and_release_evidence():
    j=model.study()
    r=j["extended_3mm"]
    old=model.hold.fb.dynamics.load(*model.SOURCE)["cases"]["3mm"]
    poses=old["poses"]+r["poses"]
    commands=old["commands"]+r["commands"]
    assert model.hold.combined.windows(poses,commands,.001)==r["first_end_ticks"]==dict(kinematic=78,command=12,combined=78)
    assert [c["tick"] for c in commands[-12:]]==list(range(66,78))
    assert len(r["commands"])==6
    assert r["clipped_updates"]==0 and r["failure"] is None and r["min_joint_travel_margin_rad"]>0
    assert r["clearance"]["observed_sampled_pass"] and r["release_state"]==r["final_state"]
    assert r["first_hold_original_status"]==r["original_status"]=="budget_exhausted"
    assert r["elapsed_ticks_by_stage"]==dict(outbound=25,first_hold=73,inbound=25,destination_hold=78)
    assert r["total_detour_ticks"]==201 and r["elapsed_detour_s"]==201/48
    assert not model.hold.combined.windows(poses[:-1],commands[:-1],.001)["combined"]
