"""Cartesian readback from an ideal finite-resolution joint encoder at frozen IK knots."""
import argparse
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cartesian_arch_origins as arch

SOURCE=("embodiment-cartesian-arch-origins-v1.json","00307296be9b45286b4e9e7159922f78319ff809d518abaec59798504fb77f2e")


def decode(q_rad,bits):
    if type(bits) is not int or not 1<=bits<=32:
        raise ValueError("Supply an encoder resolution from 1 to 32 integer bits per turn")
    q=np.asarray(q_rad,dtype=float)
    if q.ndim!=1 or not np.isfinite(q).all():
        raise ValueError("Expected finite joint angles")
    step=math.tau/(2**bits)
    return np.rint(q/step)*step


def study(bits):
    family=arch.family
    src=family.base.retime.policy.segments.load(*SOURCE)
    arm=family.bc._changed_forearm_length(family.bc.build_arm(),.02)
    design=family.digest(arm.model_dump(mode="json"))
    cases=[]
    for route in src["references"]:
        if route["design_sha256"]!=design or route["split"]!="held_out":
            raise ValueError("Unmatched design or source split")
        for name,trial in route["policies"].items():
            rows=[]
            for r in trial["rows"]:
                q=r["retained_q_rad"]
                actual=forward_kinematics(arm,q).tool_position()
                if not np.allclose(actual,r["achieved_m"],rtol=0,atol=1e-12):
                    raise ValueError("Archived FK disagrees with geometry")
                measurement=decode(q,bits)
                xyz=forward_kinematics(arm,measurement).tool_position()
                error=math.dist(xyz,r["goal_m"])
                readback_pass=bool(r["ik"]["success"] and error<=family.paths.PROTOCOL["tolerance_m"])
                rows.append(dict(knot=r["sample"],q_readback_rad=measurement.tolist(),xyz_readback_m=xyz.tolist(),
                                 readback_displacement_m=math.dist(actual,xyz),actual_error_m=r["goal_error_m"],
                                 readback_error_m=error,ik_success=r["ik"]["success"],actual_pass=r["passes"],
                                 readback_pass=readback_pass))
            cases.append(dict(policy=name,task_id=route["task_id"],record_id=route["record_id"],
                              reference_sha256=family.digest(trial),samples=rows))
    return dict(schema="daedalus.encoder_pose_readback.v1",source_sha256=SOURCE[1],design_sha256=design,
                checkpoint_sha256=src["checkpoint_sha256"],teacher_sha256=src["teacher_sha256"],
                bits_per_turn=bits,step_rad=math.tau/(2**bits),cases=cases,
                scope="Ideal independent uniform joint-angle quantizers with zero-phase grids and nearest-even ties. "
                      "Unwrapped retained IK states; the decoded positions are observations only. No control feedback, "
                      "backlash, calibration error or vendor accuracy model. Four translations of one synthetic shape.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--bits",type=int,required=True)
    print(json.dumps(study(cli.parse_args().bits),sort_keys=True,indent=2,allow_nan=False))
