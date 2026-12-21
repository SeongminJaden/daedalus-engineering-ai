"""Replay the original moving controller from the higher-damping first holds."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_return as leg

SOURCE=("embodiment-behavior-clone-detour-damping-v1.json",
        "96deab7ceba57baf0a9959a9b7514e7237fc80a619ef576fe17391fe1372e226")
BASELINE=("embodiment-behavior-clone-detour-return-v1.json",
          "acfd80b4c3e8d38b326f5665694275c6afa10fabde90d58f094e9c193a0dd61d")


def study():
    fb=leg.hold.fb
    holds=fb.dynamics.load(*SOURCE)
    baseline=fb.dynamics.load(*BASELINE)
    start,target,n=leg.protocol()
    if (holds["trial_damping_s1"]!=13.2 or holds["integral_gain_s3"]!=48. or fb.KD!=12. or
            baseline["start_q_rad"]!=start.tolist() or baseline["target_q_rad"]!=target.tolist() or
            n!=baseline["leg_updates"]):
        raise ValueError("Changed hold or moving protocol")
    names=("2mm","3mm")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(names,pool.map(leg.from_release,(2,3),[holds["cases"][k] for k in names]),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_damped_return.v1",source_sha256=SOURCE[1],
        prior_return_sha256=BASELINE[1],cases=cases,leg_updates=n,plant_hz=192,controller_hz=48,
        start_q_rad=start.tolist(),target_q_rad=target.tolist(),payload_kg=.25,
        first_hold_damping_s1=holds["trial_damping_s1"],moving_damping_s1=fb.KD,moving_kp_s2=fb.KP,
        scope="Return from the achieved releases with the original moving gains and last applied integral "
              "acceleration frozen. Clearance sampled at control ticks; joint travel checked at plant substeps. "
              "Destination hold and its deadline remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
