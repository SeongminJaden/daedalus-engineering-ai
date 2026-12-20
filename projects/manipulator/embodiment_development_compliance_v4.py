"""Complete the midpoint development comparison across model assignment and encoder phase."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_development_compliance as base
from .embodiment_development_compliance_v2 import interval

PARENT = "embodiment-development-compliance-v3.json"
PARENT_SHA = "55120a68c2ec65ec643f41a6ed5240c7268266ca30efe3b99c57ee01394ae86b"


def replay(filename):
    return base.case(filename, phase=.5, assignment="torque_only")


def bias(matched, torque):
    if any(matched[key] != torque[key] for key in ("task_id","task_sha256","sample_count","budget_m","effective_baseline_nm_rad")):
        raise ValueError("Incompatible paired development histories")
    feasible = matched["status"] == torque["status"] == "feasible"
    return dict(minimum_nm_rad=torque["minimum_effective_nm_rad"]-matched["minimum_effective_nm_rad"] if feasible else None,
                **{name+"_peak_m":p["displacement_m"]-matched["peaks"][name]["displacement_m"] for name,p in torque["peaks"].items()})


def combine(parent, fresh):
    matched = parent["matched"]
    blocks = [("matched",0.,matched["zero_phase_cases"]),("matched",.5,matched["half_phase_cases"]),
              ("torque_only",0.,parent["torque_only_cases"]),("torque_only",.5,fresh)]
    tasks = ["panel_rows-01","panel_rows-02"]
    if any([r["task_id"] for r in rows] != tasks for _,_,rows in blocks):
        raise ValueError("Expected the two registered stations for every assignment and phase")
    pairs = []
    for index, task in enumerate(tasks):
        mz,mh,tz,th = (rows[index] for _,_,rows in blocks)
        zero,half = bias(mz,tz),bias(mh,th)
        pairs.append(dict(task_id=task,zero_torque_only_minus_matched=zero,half_torque_only_minus_matched=half,
                          half_minus_zero_bias={k:half[k]-zero[k] if None not in (half[k],zero[k]) else None for k in zero}))
    common = interval([row for _,_,rows in blocks for row in rows])
    witnesses = [dict(task_id=r["task_id"],assignment=a,velocity_phase=p,tick=r["lower_binding_tick"])
                 for a,p,rows in blocks for r in rows if common and r["minimum_effective_nm_rad"]==common[0]]
    return dict(schema="daedalus.development_compliance.v4",parent_sha256=PARENT_SHA,parent=parent,split="development",
                source_sha256=base.SOURCES,velocity_phase=.5,torque_only_half_cases=fresh,station_bias_comparisons=pairs,
                condition_count=8,common_effective_interval_nm_rad=common,lower_binding_conditions=witnesses,
                scope="Two stations, matched and torque-only geometry, zero and half-bin encoder phases at "
                      "5.96 mm wall. Sampled equivalent-static displacement on the eight rigid development trajectories.")


def study():
    parent = base.ref.frozen(PARENT,PARENT_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        return combine(parent,list(pool.map(replay,base.SOURCES)))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
