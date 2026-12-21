"""One-axis integral-cap intervention on the ranked stop under the original deadline."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from . import embodiment_behavior_clone_static_compensation as static

hold=static.hold
SOURCE=("embodiment-behavior-clone-static-compensation-v1.json",
        "e7163c32089464a39db46bc2f673e167244ced461ce49c9928d8ce40a651ba35")


def study():
    load=hold.fb.dynamics.load
    diag=load(*SOURCE)
    baseline=load(*static.SOURCE)
    if diag["hold_archive_sha256"]!=static.SOURCE[1]:
        raise ValueError("Static diagnosis and hold use different controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(partial(hold.run,wrist_cap=5.),(2,3)),strict=True))
    for name,row in cases.items():
        old=baseline["cases"][name]
        if row["arrival"]!=old["arrival"]:
            raise ValueError("Initial state differs from paired control")
        divergence=next((i for i,(c,b) in enumerate(zip(row["commands"],old["commands"]))
                         if c["integral_rad_s2"]!=b["integral_rad_s2"]),None)
        if divergence is None or (row["commands"][:divergence]!=old["commands"][:divergence]
                                  or row["poses"][:divergence+1]!=old["poses"][:divergence+1]):
            raise ValueError("Expected shared trajectory until the prior cap binds")
        row["first_changed_command_tick"]=divergence
        row["old_first_end_ticks"]=old["first_end_ticks"]
        row["old_final_pose"]=old["poses"][-1]
        row["final_window_peak_residual_nm"]=np.max(abs(np.array([c["channel_residual_nm"]
                                                      for c in row["commands"][-12:]])),axis=0).tolist()
    return hold.fb.bc.seal(dict(schema="daedalus.bc_wrist_cap.v1",static_source_sha256=SOURCE[1],
        baseline_sha256=static.SOURCE[1],target_tick=36,controller_hz=48,plant_hz=192,deadline_ticks=72,
        payload_kg=.25,ki_s3=48.,joint_names=diag["joint_names"],caps_rad_s2=[3.,3.,3.,3.,5.,3.],
        torque_limit_nm=10.,position_limit_m=.0005,speed_limit_m_s=.001,
        window_ticks=12,command_residual_limit_nm=.001,cases=cases,
        scope="Both holds start from the recorded arrivals under the same midpoint model and rest target. "
              "Windows retain pose-matched applied-command residuals as a diagnostic. Sampled clearance, "
              "known TCP point load; no physical sensor or hardware qualification."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
