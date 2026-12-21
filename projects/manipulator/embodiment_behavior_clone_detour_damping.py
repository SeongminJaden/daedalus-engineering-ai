"""Check one common increase in damping at both archived first-hold arrivals."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_behavior_clone_detour_hold as hold
from . import embodiment_behavior_clone_detour_gain as prior

GAIN_SOURCE=("embodiment-behavior-clone-detour-gain-v1.json",
             "72713bd8e0d7c4ca319b03d9140e869207a9e59d174bb4489474bcd3ef043da4")
DAMPING=13.2


def last_window(row):
    poses=row["poses"][-13:]
    commands=row["commands"][-12:]
    return dict(first_pose_tick=poses[0]["tick"],end_tick=poses[-1]["tick"],
                speed_failed=[p["tick"] for p in poses if p["tcp_speed_m_s"]>.001],
                position_failed=[p["tick"] for p in poses if p["position_error_m"]>.0005],
                residual_failed=[c["tick"] for c in commands if max(map(abs,c["channel_residual_nm"]))>.001],
                max_speed_m_s=max(p["tcp_speed_m_s"] for p in poses))


def study():
    fb=hold.hold.fb
    controls=fb.dynamics.load(*prior.BASELINE)
    gain=fb.dynamics.load(*GAIN_SOURCE)
    protocol=fb.dynamics.load(*hold.leg.extension.SOURCE)
    if protocol["ki_s3"]!=48. or fb.KD!=12. or gain["baseline_sha256"]!=prior.BASELINE[1]:
        raise ValueError("Baseline gain protocol changed")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=dict(zip(("2mm","3mm"),pool.map(partial(hold.run,damping=DAMPING),(2,3)),strict=True))
    comparisons={}
    for name,current in trials.items():
        rows={"baseline":controls["cases"][name],"integral_gain_trial":gain["cases"][name],"damping_trial":current}
        if any(r[k]!=current[k] for r in rows.values() for k in ("initial_state","carried_integral_rad_s2")):
            raise ValueError("Mismatched hold arrivals")
        comparisons[name]={label:dict(status=r["status"],end_ticks=r["first_end_ticks"],last_window=last_window(r))
                           for label,r in rows.items()}
    return fb.bc.seal(dict(schema="daedalus.bc_detour_damping.v1",baseline_sha256=prior.BASELINE[1],
        previous_gain_trial_sha256=GAIN_SOURCE[1],motion_sha256=hold.SOURCE[1],integral_gain_s3=48.,
        baseline_damping_s1=fb.KD,trial_damping_s1=DAMPING,cases=trials,comparisons=comparisons,
        scope="Single 10% increase in derivative gain during the first hold only. Full original 250 ms "
              "kinematic and modeled command-residual gate within 72 updates. No replay beyond first hold."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
