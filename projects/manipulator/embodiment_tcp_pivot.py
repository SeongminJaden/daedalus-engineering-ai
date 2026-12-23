"""Identify a fixed TCP point from flange poses, assuming a common stationary pivot.

python -m projects.manipulator.embodiment_tcp_pivot [observations.json]
The input names its transform convention and units; each pose maps flange-local
coordinates into the base frame. Only point translation is identifiable here.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from core.assembly.frames import is_rigid_transform
from . import embodiment_independent_pose_route as pose_solver

POSES = ("embodiment-independent-pose-route-v1.json","ff2f5e83b6085392896c1b89be5f6965004b8773bd42f995b5e22671283dfaff")
EXTENSION = ("embodiment-arch-tcp-route-budget-v1.json","18c488887e4306d501be6fc71d18d8c29eb620903d99830eabac63dc081d4fc0")
SCHEMA = "daedalus.tcp_pivot_observations.v1"
ORIENTATIONS_DEG = ((0,0,0),(15,0,0),(0,15,0),(-10,0,10))


def fit(observations):
    if (observations.get("schema") != SCHEMA or observations.get("transform") != "base_from_flange"
            or observations.get("translation_unit") != "m"):
        raise ValueError("Expected versioned base_from_flange transforms in metres")
    poses = observations.get("poses")
    result = dict(status="missing_observations",rank=None,singular_values=None,condition_number=None,
                  tcp_flange_m=None,pivot_base_m=None,residual_norms_m=None)
    if poses is None or (isinstance(poses,list) and not poses):
        return result
    matrices = np.asarray(poses,dtype=float)
    if (matrices.ndim != 3 or matrices.shape[1:] != (4,4) or not np.isfinite(matrices).all()
            or not all(is_rigid_transform(t) for t in matrices)):
        raise ValueError("Invalid rigid flange transform")
    # R_i p_flange + t_i = p_base, a joint fit for the offset and unknown pivot.
    a = np.vstack([np.column_stack((t[:3,:3],-np.eye(3))) for t in matrices])
    b = -matrices[:,:3,3].reshape(-1)
    x,_,rank,sigma = np.linalg.lstsq(a,b,rcond=None)
    result.update(rank=int(rank), singular_values=sigma.tolist())
    if rank < 6:
        result["status"] = "unobservable"
        return result
    residuals = np.linalg.norm((a@x-b).reshape(-1,3),axis=1)
    result.update(status="fitted",condition_number=float(sigma[0]/sigma[-1]),tcp_flange_m=x[:3].tolist(),
                  pivot_base_m=x[3:].tolist(),residual_norms_m=residuals.tolist())
    return result


def input_record(poses):
    return dict(schema=SCHEMA,transform="base_from_flange",translation_unit="m",poses=poses)


def study():
    prior = pose_solver.route.design.prior
    bc = prior.clone.bc
    source = prior.load(*POSES)
    extension = prior.load(*EXTENSION)["extension_local_x_m"]
    case, = (c for c in source["cases"] if c["forearm_change_m"] == 0.)
    arm = bc.build_arm()
    if bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
        raise ValueError("Source design mismatch")
    first = case["rows"][0]
    if first["status"] != "accepted":
        raise ValueError("Synthetic pivot seed missing")
    seed = first["solution"]["q_rad"]
    actual = arm.model_copy(deep=True)
    actual.tool_offset_m += extension
    start = forward_kinematics(actual,seed).tool
    pivot = start[:3,3]
    records = []
    for i,rotvec_deg in enumerate(ORIENTATIONS_DEG):
        wanted = start[:3,:3] @ Rotation.from_rotvec(np.deg2rad(rotvec_deg)).as_matrix()
        sol = pose_solver.solve_seeded(actual,pivot,wanted,seed)
        accepted = sol["within_limits"] and sol["position_error_m"] <= source["position_tolerance_m"] and sol["orientation_error_rad"] <= source["orientation_tolerance_rad"]
        flange = forward_kinematics(arm,sol["q_rad"]).tool.tolist() if accepted else None
        records.append(dict(role="verification" if i==3 else "fit",rotation_vector_local_deg=rotvec_deg,
                            accepted=accepted,ik=sol,base_from_flange=flange))
    obs = input_record([r["base_from_flange"] for r in records if r["role"]=="fit" and r["accepted"]])
    result = fit(obs)
    verification = None
    if records[-1]["accepted"] and result["status"] == "fitted":
        t = np.array(records[-1]["base_from_flange"])
        predicted = t[:3,:3]@result["tcp_flange_m"]+t[:3,3]
        verification = dict(withheld_pivot_error_m=float(np.linalg.norm(predicted-result["pivot_base_m"])),
                            synthetic_offset_error_m=float(np.linalg.norm(np.subtract(result["tcp_flange_m"],[extension,0.,0.]))))
    return dict(schema="daedalus.tcp_pivot_study.v1",sources=dict([POSES,EXTENSION]),design_sha256=case["design_sha256"],
                extended_design_sha256=bc._digest(actual.model_dump(mode="json")), seed_sha256=bc._digest(seed),
                seed_pose_target_id=first["pose_target_id"], synthetic_tip_offset_m=[extension,0.,0.],
                synthetic_pivot_base_m=pivot.tolist(), records=records,observations_sha256=bc._digest(obs),fit=result,
                verification=verification,missing_control=fit(input_record(None)),
                scope="Synthetic FK observations about a prescribed fixed pivot. Flange frame is the original modeled TCP. "
                      "First three rotations are for fitting; the fourth is reserved for verification. Rotations are authored "
                      "excitation inputs, not demonstration or measured poses. Full rank describes algebraic observability; "
                      "residuals and conditioning must be evaluated against application-specific measurement uncertainty. "
                      "Tool orientation, contact force, calibration accuracy on hardware and intervening motion are unassessed.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("observations",nargs="?",type=Path)
    path = cli.parse_args().observations
    print(json.dumps(fit(json.loads(path.read_bytes())) if path else study(),indent=2,allow_nan=False))
