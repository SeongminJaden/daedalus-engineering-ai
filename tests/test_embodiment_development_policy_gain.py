import json
import numpy as np
import pytest
from projects.manipulator import embodiment_development_policy_gain as study


def test_deadline_comparison_and_partial_clip_time():
    row=dict(tick=14,goal_m=[0.,0.,0.],passes=False,error_m=.002)
    before=dict(deadlines=[row])
    after=dict(deadlines=[{**row,"passes":None,"error_m":None}])
    assert study.compare(before,after)[0]["change_m"] is None
    after["deadlines"][0]["tick"]=7
    with pytest.raises(ValueError):
        study.compare(before,after)
    partial=dict(plant_hz=400,failure=dict(substep=3),clipped_commands=2,rows=[dict(command=dict(clipped_joints=[2]))])
    assert study.clip_time(partial)==pytest.approx(.025+.0075)


def test_pinned_baseline_and_reconstructed_gain_request():
    replay=study.replay
    bc=replay.budget.bc
    result=json.loads((bc.ROOT/"embodiment-development-policy-gain-v1.json").read_text())
    prior=replay.budget.load(*study.SOURCE)
    motion=replay.budget.load(*replay.SOURCE)
    entries=replay.budget.load(*replay.budget.ENTRY)["cases"]
    assert len(result["cases"])==4
    for c in result["cases"]:
        match=lambda s:(s["policy"],s["design_sha256"])==(c["policy"],c["design_sha256"])
        control,=filter(match,prior["cases"])
        ref,=filter(match,motion["results"])
        before=control["changed_run"]
        after=c["changed_run"]
        assert bc._digest(before)==c["baseline_run_sha256"] and bc._digest(after)==c["changed_run_sha256"]
        assert after["rows"][0]==before["rows"][0]
        assert [r["time_s"] for r in c["deadlines"]]==[0,.35,.8,1.35]
        assert study.compare(before,after)==c["deadlines"]
        assert study.clip_time(after)==c["changed_clipped_s"]
        entry,=[s for s in entries if s["rollout"][0]["design_sha256"]==c["design_sha256"]]
        arm=bc._changed_forearm_length(bc.build_arm(),entry["forearm_change_m"])
        row=after["rows"][14]
        knot,=[s for s in ref["samples"] if s["segment"]==1 and s["index"]==0]
        q,v=map(np.asarray,(row["q_rad"],row["qd_rad_s"]))
        a=45.*(knot["q_rad"]-q)-12.*v
        tau=replay.plant.torque(arm,q,v,a,None,delta=0.,payload_kg=1.52)
        np.testing.assert_allclose(tau,row["command"]["requested_nm"],rtol=0,atol=1e-12)
