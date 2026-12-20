import json
import numpy as np

from projects.manipulator import embodiment_riser_endpoint_branches as model


def test_dedup_respects_angular_wrap_and_distinct_postures():
    origin=[dict(q_rad=[np.pi-1e-7,0.])]
    assert model.duplicate(origin,np.array([-np.pi,0.]))==0
    assert model.duplicate(origin,np.array([np.pi,.001])) is None


def test_archived_ik_checks_recomputed_and_failures_retained():
    ep=model.endpoints
    parent=ep.peak.ref.frozen(model.PARENT,model.PARENT_SHA)
    archive=json.loads((ep.peak.ref.ROOT/"embodiment-riser-endpoint-branches-v1.json").read_bytes())
    manifest,p=ep.cmds.qualification.assets()
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==archive["task_sha256"])
    _,_,base=next(t for t in ep.cmds.qualification.frozen_arms() if t[0]=="candidate")
    arm=ep.peak.beam.section_arm(base,parent["section_mm"])
    for name,group in archive["cases"].items():
        assert len(group["attempts"]) == 34 and len({r["seed_id"] for r in group["attempts"]}) == 34
        assert 0 < group["solved_attempts"] < len(group["attempts"])
        for a in group["attempts"]:
            q=np.array(a["result_q_rad"])
            err=ep.pose_error(ep.peak.beam.forward_kinematics(arm,q).tool,task[name]["position_m"],
                              ep.Rotation.from_euler("xyz",task[name]["extrinsic_xyz_deg"],degrees=True).as_matrix())
            passed=(arm.within_limits(q,tol=0) and err["position_m"]<=archive["rules"]["position_m"]
                    and err["orientation_rad"]<=archive["rules"]["angle_rad"])
            assert passed==(a["status"]=="solved")
            assert model.duplicate(group["solutions"],q)==a["solution_index"] if passed else a["solution_index"] is None
        for i,s in enumerate(group["solutions"]):
            assert model.duplicate(group["solutions"][:i],np.array(s["q_rad"])) is None
            assert (s["gravity"]["norm_m"]<=archive["limit_m"])==(i in group["passing_solution_indices"])
