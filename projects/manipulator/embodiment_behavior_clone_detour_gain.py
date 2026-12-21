"""Compare one shared 25% integral gain increase at the first detour hold."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_hold as baseline_hold

hold=baseline_hold.hold
leg=baseline_hold.leg
SOURCE=baseline_hold.SOURCE
BASELINE=("embodiment-behavior-clone-detour-hold-v1.json",
          "947c5816717b1d861cc1b9bba2c249bafb5f91e7a23c91508582c4dfeb27dfa0")
GAIN=60.


def run(wall):
    return baseline_hold.run(wall, integral_gain=GAIN)


def study():
    if hold.fb.dynamics.load(*leg.extension.SOURCE)["ki_s3"]!=48.:
        raise ValueError("Unexpected baseline integral gain")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    prior=hold.fb.dynamics.load(*BASELINE)
    comparisons={}
    for name,new in cases.items():
        baseline=prior["cases"][name]
        for key in ("initial_state","carried_integral_rad_s2"):
            if baseline[key]!=new[key]:
                raise ValueError("First hold handoff changed")
        comparisons[name]=dict(baseline_status=baseline["status"],baseline_end_ticks=baseline["first_end_ticks"],
                               updated_status=new["status"],updated_end_ticks=new["first_end_ticks"])
    return hold.fb.bc.seal(dict(schema="daedalus.bc_detour_gain.v1",baseline_sha256=BASELINE[1],
        baseline_gain_s3=48.,updated_gain_s3=GAIN,comparisons=comparisons,wrist_roll_offset_deg=5,wrist_pitch_integral_cap_rad_s2=5.3,source_sha256=SOURCE[1],
        controller_source_sha256=leg.extension.SOURCE[1],reference_tick=72,hold_budget_ticks=72,
        window_ticks=12,controller_hz=48,plant_hz=192,cases=cases,
        scope="Carry both actual joint states and the moving leg's frozen integral. Resume integral accumulation "
              "at the first hold command. A fresh 250 ms window requires all 13 bounding motion samples and 12 "
              "shoulder/elbow residuals. Residuals are pose-matched applied commands minus modeled gravity. "
              "Clearance sampled at control ticks. Known 250 g TCP point load. Single shared gain change in synthetic development simulation. Subsequent motion and destination hold were not replayed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
