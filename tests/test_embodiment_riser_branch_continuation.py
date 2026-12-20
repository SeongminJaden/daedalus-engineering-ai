import json
import numpy as np

from projects.manipulator import embodiment_riser_branch_continuation as study


def test_hard_stop_crossing_is_not_shortened_by_wrapping():
    result=study.travel([[3.1,-.1],[-3.1,.1],[-3.,0.]])
    np.testing.assert_allclose(result["total_absolute_rad"],[6.3,.3])
    assert result["maximum_step_rad"]==6.2


def test_saved_branches_follow_registered_task_and_match_physical_joint_coordinates():
    ref=study.ep.peak.ref
    result=json.loads((ref.ROOT/"embodiment-riser-branch-continuation-v1.json").read_bytes())
    parent=ref.frozen(study.PARENT,study.PARENT_SHA)
    qual=ref.frozen(study.ep.cmds.QUAL,study.ep.cmds.QUAL_SHA)
    path,=(r for r in qual["tasks"] if r["task_sha256"]==result["task_sha256"])
    _,_,arm=next(t for t in study.ep.cmds.qualification.frozen_arms() if t[0]=="candidate")
    assert [c["start_solution_index"] for c in result["cases"]]==parent["cases"]["start"]["passing_solution_indices"]
    for c in result["cases"]:
        assert len(c["knots"])==13
        for rec,target in zip(c["knots"],path["reference"],strict=True):
            q=rec["q_rad"]
            fk=study.ep.peak.beam.forward_kinematics(arm,q).tool
            err=study.ep.pose_error(fk,target["position_base_m"],np.array(target["rotation_base"]))
            assert rec["solved"]==(err["position_m"]<=1e-7 and err["orientation_rad"]<=1e-7 and arm.within_limits(q,tol=0.))
        if c["sampled_checks_pass"]:
            assert all(r["static_displacement_m"]<=1e-6 for r in c["knots"])
            finish=parent["cases"]["finish"]["solutions"][c["finish_solution_index"]]
            np.testing.assert_allclose(c["knots"][-1]["q_rad"],finish["q_rad"],rtol=0,atol=study.branches.DEDUP_RAD)
            assert c["travel"]==study.travel([r["q_rad"] for r in c["knots"]])
