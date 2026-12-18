"""Independent world-space point tasks. Emit one paired JSONL record per design."""
import argparse
import json

from .arm import build_arm
from .embodiment_ik import solve_position
from .embodiment_pilot import _digest
from .startup_torque import _changed_forearm_length


SEED = (0., -.25, .5, 0., -.25, 0.)
# Coordinates are prescribed in metres, independently of any arm's FK.
TASKS = (
    ("near_center","development",(.40,.18,.02)),
    ("near_side","development",(.42,.24,.08)),
    ("forward","held_out",(.50,.20,.06)),
    ("far_forward","held_out",(.60,.15,.04)),
    ("outside_workspace","negative_control",(.85,.20,.10)),
)


def cartesian_rows(split=None,limits=(10.,)*6):
    import math
    if len(limits)!=6 or not all(math.isfinite(v) and v>0 for v in limits):
        raise ValueError("Supply six finite positive joint torque limits")
    arm = build_arm()
    for name,partition,target in TASKS:
        if split is not None and partition!=split:
            continue
        task_id = _digest(["world_point.v1",name,partition,target])
        for delta in (-.02,0.,.02):
            design = _changed_forearm_length(arm,delta)
            design_id = _digest(design.model_dump(mode="json"))
            yield dict(schema="daedalus.embodiment_cartesian.v1",task=name,split=partition,task_id=task_id,
                       design_sha256=design_id,row_id=_digest([task_id,design_id,SEED,list(limits),"v1"]),
                       target_world_m=target,initial_q_rad=SEED,forearm_change_m=delta,
                       joint_names=[j.name for j in design.actuated_joints()],payload_kg=0.,
                       assumed_density_kg_m3=2700.,**solve_position(design,target,SEED,.005,limits,100,2700.))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split",choices=["development","held_out","negative_control"])
    parser.add_argument("--output-limits-nm",type=float,nargs=6,default=[10.]*6)
    args = parser.parse_args()
    try:
        for row in cartesian_rows(args.split,args.output_limits_nm):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
