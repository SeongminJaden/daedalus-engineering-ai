"""Compare two versus four completed outbound commands for a single payload update."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_behavior_clone_detour_early_mass as early

SOURCE=("embodiment-behavior-clone-detour-early-mass-v1.json",
        "17835f23982987e73ad1b807fe0dc91b61cfbaa4f2c151181de31891e299e560")


def metrics(row):
    motion,hold=row["motion"],row["hold"]
    stages=(motion["motion"],hold)
    clearances=[v["margin_m"] for s in stages for v in s["clearance"]["minima"]["observed"].values()]
    return dict(arrival_error_m=motion["arrival"]["position_error_m"],hold_status=hold["status"],
                first_end_ticks=hold["first_end_ticks"],estimate_error_g=1000*(row["fit"]["estimate_kg"]-row["plant_payload_kg"]),
                minimum_torque_headroom_nm=min(stages[0]["requested_headroom_nm"],hold["torque_headroom_nm"]),
                clipped_updates=sum(r["clipped_updates"] for r in stages),minimum_sampled_clearance_m=min(clearances),
                minimum_travel_margin_rad=min(motion["control_tick_travel_margin_rad"],hold["min_joint_travel_margin_rad"]))


def study():
    four=early.fb.dynamics.load(*SOURCE)
    if four["update_before_zero_based_command"]!=4 or four["fixed_source_sha256"]!=early.fit.SOURCE[1]:
        raise ValueError("Changed four-command reference")
    names=("2mm","3mm")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=dict(zip(names,pool.map(partial(early.run,completed=2),(2,3)),strict=True))
    pairs={}
    for name,rows in trials.items():
        pairs[name]={}
        for mass,new in rows.items():
            old=four["cases"][name][mass]
            for row in (old,new):
                m=row["motion"]
                if early.fb.bc._digest([m["motion"]["control_tick_q_rad"][:3],m["applied_commands_nm"][:2]])!=new["fit"]["prefix_sha256"]:
                    raise ValueError("Different paired prefix")
            pairs[name][mass]=dict(two=metrics(new),four=metrics(old))
    return early.fb.bc.seal(dict(schema="daedalus.bc_detour_two_mass.v1",source_sha256=SOURCE[1],cases=trials,
        comparison=pairs,control_hz=48,update_before_zero_based_command=2,scope="Estimate from three noise-free "
        "positions and two completed commands. One interior sample with six joint equations. Actuator headroom and "
        "clearance cover the outbound leg and the observed hold, including timeouts. "
        "No update latency, measurement uncertainty, return or continuous clearance guarantee."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
