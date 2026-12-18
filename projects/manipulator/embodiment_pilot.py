"""Paired open-loop replay. Targets are the reference arm's tool positions in metres."""
import argparse
import hashlib
import json
import math

from core.assembly import forward_kinematics, joint_torques
from .arm import build_arm
from .startup_torque import _changed_forearm_length


# Frozen synthetic commands in radians at 0.5 s intervals. No feedback or IK.
COMMANDS = (
    (0., 0., 0., 0., 0., 0.),
    (.1, -.15, .2, .05, -.1, 0.),
    (.2, -.3, .4, .1, -.2, .05),
    (.3, -.45, .6, .15, -.3, .1),
    (.4, -.6, .8, .2, -.4, .15),
)


def _digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def pilot_rows(changes=(0., .02), tolerance=.005):
    changes = tuple(0.0 if x==0 else float(x) for x in changes)
    tolerance = float(tolerance)
    if (len(set(changes)) != len(changes) or len(changes)<2 or 0 not in changes
            or not all(math.isfinite(x) for x in changes)):
        raise ValueError("Supply distinct finite forearm changes including zero and a counterfactual")
    if not math.isfinite(tolerance) or tolerance<0:
        raise ValueError("Position tolerance must be finite and nonnegative")
    reference = build_arm()
    length = reference.link("forearm").length_m
    if any(not math.isfinite(length+x) or length+x<=0 for x in changes):
        raise ValueError("Forearm lengths must be positive and finite")
    joints = reference.actuated_joints()
    trajectory = _digest(dict(q_rad=COMMANDS,dt_s=.5,joints=[j.name for j in joints]))
    reference_hash = _digest(reference.model_dump(mode="json"))
    variants = [(x,_changed_forearm_length(reference,x)) for x in sorted(changes)]
    designs = {x:_digest(arm.model_dump(mode="json")) for x,arm in variants}
    for i,q in enumerate(COMMANDS):
        if any(not j.lower_limit<=angle<=j.upper_limit for j,angle in zip(joints,q,strict=True)):
            raise ValueError("Frozen command exceeds joint travel")
        target = forward_kinematics(reference,q).tool_position().tolist()
        pair = f"{reference_hash}:{trajectory}:{i}"
        for change,arm in variants:
            position = forward_kinematics(arm,q).tool_position().tolist()
            error = math.dist(target,position)
            yield dict(schema="daedalus.embodiment_pilot.v1",source="synthetic_open_loop_fk",
                       pair_id=pair,design_sha256=designs[change],row_id=_digest([pair,designs[change],tolerance]),time_s=.5*i,sample=i,
                       trajectory_sha256=trajectory,reference_model_sha256=reference_hash,
                       joint_names=[j.name for j in joints],q_rad=list(q),forearm_length_m=length+change,
                       forearm_change_m=change,reference_target_m=target,tool_position_m=position,
                       position_error_m=error,position_tolerance_m=tolerance,success=error<=tolerance,
                       failure_reason=None if error<=tolerance else "position_tolerance_exceeded",
                       static_holding_torque_nm=joint_torques(arm,q,2700.).tolist(),
                       assumed_density_kg_m3=2700.,payload_kg=0.)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--forearm-change-m",type=float,nargs="+",default=[0.,.02])
    parser.add_argument("--position-tolerance-m",type=float,default=.005)
    args = parser.parse_args()
    try:
        for row in pilot_rows(args.forearm_change_m,args.position_tolerance_m):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
