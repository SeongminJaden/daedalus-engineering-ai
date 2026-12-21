import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_second_cap as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-second-cap-v1.json").read_text())


def test_exact_control_prefix_and_intervention():
    j=archive()
    prior=model.hold.fb.dynamics.load(*model.CONTROL)["cases"]
    thick=j["cases"]["3mm"]
    assert thick["reused_prefix_commands"]==72
    assert thick["poses"][:73]==prior["3mm"]["poses"] and thick["commands"][:72]==prior["3mm"]["commands"]
    thin=j["cases"]["2mm"]
    assert thin["reused_prefix_commands"]==0 and thin["initial_state"]==prior["2mm"]["initial_state"]
    i=next(i for i,c in enumerate(prior["2mm"]["commands"]) if abs(c["integral_rad_s2"][4])==5.)
    assert thin["commands"][:i]==prior["2mm"]["commands"][:i] and thin["poses"][:i+1]==prior["2mm"]["poses"][:i+1]
    assert abs(thin["commands"][i]["integral_rad_s2"][4])>5.


def test_boundary_windows_and_limits():
    src=model.hold.fb.dynamics.load(*model.SOURCE)
    for r in archive()["cases"].values():
        q=np.array(src["target_q_rad"])
        cap=np.array([3.,3.,3.,3.,5.3,3.])
        f=np.array(r["carried_integral_rad_s2"])
        for p,c in zip(r["poses"][:-1],r["commands"],strict=True):
            f=np.clip(f+(q-p["q_rad"]),-cap,cap)
            np.testing.assert_allclose(f,c["integral_rad_s2"],atol=1e-13)
        assert len(r["commands"])<=120 and r["deadline_state"]==r["poses"][72]
        assert r["deadline_end_ticks"]==model.hold.combined.windows(r["poses"][:73],r["commands"][:72],.001)
        assert r["first_end_ticks"]==model.hold.combined.windows(r["poses"],r["commands"],.001)
        assert r["min_joint_travel_margin_rad"]>0 and r["clearance"]["observed_sampled_pass"]
        assert r["failure"] is None and r["clipped_updates"]==0
