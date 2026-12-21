import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_second_extension as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-second-extension-v1.json").read_text())


def test_deadline_and_state_continuity():
    j=archive()
    parent=model.hold.fb.dynamics.load(*model.SOURCE)
    leg=model.hold.fb.dynamics.load(*model.preceding.SOURCE)
    for name,r in j["cases"].items():
        old=parent["cases"][name]
        assert r["deadlines"]=={"72":old["deadline_end_ticks"],"120":old["first_end_ticks"]}
        assert all(v["combined"] is None for v in r["deadlines"].values())
        assert r["initial_state"]==old["final_state"]
        assert r["carried_integral_rad_s2"]==old["final_integral_rad_s2"]
        f=np.array(r["carried_integral_rad_s2"])
        caps=np.array([3,3,3,3,5.3,3])
        for p,c in zip([old["poses"][-1]]+r["poses"][:-1],r["commands"],strict=True):
            f=np.clip(f+(np.array(leg["target_q_rad"])-p["q_rad"]),-caps,caps)
            assert p["tick"]==c["tick"]
            np.testing.assert_allclose(f,c["integral_rad_s2"],rtol=0,atol=1e-13)
        assert len(r["commands"])<=48 and r["commands"][0]["tick"]==120


def test_overlapping_windows_and_cycle_time():
    j=archive()
    prior=model.hold.fb.dynamics.load(*model.SOURCE)
    for name,r in j["cases"].items():
        old=prior["cases"][name]
        poses=old["poses"]+r["poses"]
        commands=old["commands"]+r["commands"]
        windows=model.hold.combined.windows(poses,commands,.001)
        assert windows==r["first_end_ticks"]
        assert r["cycle_completed_updates"]==dict(first_leg=51,first_hold={"2mm":84,"3mm":78}[name],
                                                 second_leg=76,second_hold=len(commands))
        assert r["cycle_elapsed_s"]==sum(r["cycle_completed_updates"].values())/48
        assert r["clearance"]["observed_sampled_pass"] and r["clipped_updates"]==0 and r["failure"] is None
        assert r["release_eligible"]==(windows["combined"] is not None)
        if r["release_eligible"]:
            assert poses[-1]["tick"]==windows["combined"]
        else:
            assert poses[-1]["tick"]==168 and r["release_state"] is None
