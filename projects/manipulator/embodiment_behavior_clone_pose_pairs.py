"""Separate two forearm wall models at hypothetical stops on the direct approach."""
from itertools import combinations
import json
import math
import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_ambiguity as ambiguity
from . import embodiment_behavior_clone_thin_task as thin

fb = ambiguity.fb
REFERENCE = "embodiment-behavior-clone-ambiguity-v1.json"
REFERENCE_SHA = "1d51a920ffd7fa07d2e86988bad2f381c37d85fe8bcab13da3ed123ec38b0bcd"


def fraction(tick):
    u=tick/96
    return u**3*(10-15*u+6*u*u)


def stop_cost(pair):
    stops=sorted(set((0,*pair,96)))
    # Quintic peak acceleration scales as distance/duration^2. On [0,1]
    # this duration bound also satisfies the original peak velocity.
    segments=[math.ceil(96*math.sqrt(fraction(b)-fraction(a))) for a,b in zip(stops,stops[1:])]
    return dict(segment_ticks=segments,additional_motion_ticks=sum(segments)-96,
                acquisition_s=.1,incremental_s=(sum(segments)-96)/48+.1)


def study():
    reference=fb.dynamics.load(REFERENCE,REFERENCE_SHA)
    src=fb.dynamics.load(thin.SOURCE,thin.SOURCE_SHA)
    if src["thin"]["loaded"]["approach"]["termination"]!="complete":
        raise ValueError("Missing completed approach")
    arm=thin.access.loaded.model.source.matched.inputs()[-2]
    arms={3:arm,2:thin.access.geometry(arm,src["sections"])}
    axes=[next(i for i,j in enumerate(arm.actuated_joints()) if j.name==name)
          for name in ("j2_shoulder","j3_elbow")]
    start,end=np.array(src["start_q_rad"]),np.array(src["goal_q_rad"])
    rho=thin.access.loaded.model.source.DENSITY
    poses={}
    for tick in range(0,97,12):
        q=fb.dynamics.quintic(start,end,tick/96,2.)[0]
        s=(-position_jacobian(arm,q).T@gravity_vector())[axes]
        tares={w:joint_torques(a,q,rho)[axes].tolist() for w,a in arms.items()}
        physical={w:joint_torques(a,q,rho,tip_force_n=.25*gravity_vector()) for w,a in arms.items()}
        poses[tick]=dict(q_rad=q.tolist(),sensitivity_nm_per_kg=s.tolist(),tares_nm=tares,
            loaded_nm={w:t[axes].tolist() for w,t in physical.items()},
            min_static_torque_headroom_nm=min(10.-float(max(abs(t))) for t in physical.values()))
    rows=[]
    for pair in combinations(poses,2):
        points=[poses[t] for t in pair]
        s=[p["sensitivity_nm_per_kg"] for p in points]
        bounds={w:float(ambiguity.certificate([p["loaded_nm"][w] for p in points],
                    [p["tares_nm"][5-w] for p in points],s)[0]) for w in arms}
        headroom=min(p["min_static_torque_headroom_nm"] for p in points)
        rows.append(dict(ticks=list(pair),ambiguity_nm_by_wall=bounds,worst_ambiguity_nm=min(bounds.values()),
                         distinguishes_at_registered_bound=min(bounds.values())>reference["registered_sensor_bound_nm"],
                         static_headroom_nm=headroom,stop_cost=stop_cost(pair)))
    rows.sort(key=lambda r:(-r["worst_ambiguity_nm"],r["stop_cost"]["incremental_s"],r["ticks"]))
    eligible=[r for r in rows if r["static_headroom_nm"]>=0]
    frontier=[r["ticks"] for r in eligible if not any(
        p["worst_ambiguity_nm"]>=r["worst_ambiguity_nm"] and p["stop_cost"]["incremental_s"]<=r["stop_cost"]["incremental_s"]
        and (p["worst_ambiguity_nm"]>r["worst_ambiguity_nm"] or p["stop_cost"]["incremental_s"]<r["stop_cost"]["incremental_s"])
        for p in eligible)]
    return fb.bc.seal(dict(schema="daedalus.bc_pose_pairs.v1",source_sha256=thin.SOURCE_SHA,
        ambiguity_reference_sha256=REFERENCE_SHA,registered_error_nm=reference["registered_sensor_bound_nm"],
        prior_hold_threshold_nm=min(v["minimum_bound_nm"] for v in reference["cases"].values()),
        poses=poses,ranked_pairs=rows,pareto_pairs=frontier,
        scope="Nine prescribed poses from the completed 2 s approach, every 12 control updates. Static readings "
              "assume rest with a 250 g load and any constant offset per channel. Physical poses and readings "
              "at inserted stops are unmeasured. Split the same joint-space line into rest-to-rest quintics "
              "bounded by original peak joint speeds and accelerations, rounding each duration up to a 48 Hz "
              "tick. Charge 50 ms per simultaneous shoulder/elbow reading pair, including endpoint readings. "
              "No measured settling time or dynamic torque/clearance verification for the revised motion. "
              "Selection is available only after the second reading. It cannot correct the preceding approach."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
