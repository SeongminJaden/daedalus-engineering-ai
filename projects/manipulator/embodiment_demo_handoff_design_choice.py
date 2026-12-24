"""Compare forearm lengths on one synthetic development task under both saved branches.

Minimize the larger route-error integral subject to a terminal error budget met
by both branches. Compare all lengths at each attained worst-branch terminal
error and at the source's 5 mm goal tolerance. Gravity-only beam response at
each recorded configuration is a demand metric. No material limit, moving-load
model, deployment gate, physical success, or held-out evaluation is inferred.
"""
import argparse
import json
import math

import numpy as np
from . import embodiment_demo_teacher_handoff as prior
from . import embodiment_demo_pose_beam as beam

SOURCE = ("embodiment-demo-teacher-handoff-v1.json",
          "6e43e5e407f506f3bdc14e3df6ee67819832be3a059b3a3d782a905fbf00a247")


def choose(candidates, cap):
    if type(cap) not in (float,int) or not math.isfinite(cap) or cap < 0:
        raise ValueError("Expected finite nonnegative terminal error in metres")
    eligible = [c for c in candidates if c["worst"]["terminal_error_m"] <= cap]
    optimum = min((c["worst"]["error_integral_m_s"] for c in eligible),default=None)
    return dict(cap_m=cap, eligible_changes_m=[c["change_m"] for c in eligible],
                minimizing_changes_m=[c["change_m"] for c in eligible if c["worst"]["error_integral_m_s"]==optimum])


def study(cap=None):
    h = prior.load(*SOURCE)
    clone = prior.load(prior.gate.PARENT,prior.gate.PARENT_SHA)
    sim = prior.sim
    if (h["trajectory_group_id"]!=clone["trajectory_group_id"] or h["density_kg_m3"]!=beam.payload.base.DENSITY
            or h["payload_kg"]!=0 or h["split"]!="development"):
        raise ValueError("Task or loading mismatch")
    candidates = []
    for pair in h["cases"]:
        arm = sim._changed_forearm_length(sim.build_arm(),pair["change_m"])
        run, = [r for r in clone["runs"] if r["trace_sha256"]==pair["trace_sha256"]]
        if (sim._digest(arm.model_dump(mode="json"))!=pair["design_sha256"] or run["design_sha256"]!=pair["design_sha256"]
                or run["policy"]!="clone" or pair["teacher_status"]!="completed"):
            raise ValueError("Incomplete or mismatched control")
        props = beam.section(arm)
        elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        branches = {}
        for name, suffix in (("clone",run["rows"][pair["switch_tick"]:]),("teacher",pair["teacher_rows"])):
            if suffix[-1]["time_s"]!=pair["common_horizon_s"] or prior.metrics(pair["boundary"],suffix)!=pair[name]:
                raise ValueError("Source objective or time mismatch")
            rows = []
            for row in [pair["boundary"],*suffix]:
                q = np.array(row["q_rad"])
                zero = np.zeros_like(q)
                response = beam.response(arm,props,(q,zero,zero),0.,row["static_holding_nm"],elbow)
                rows.append(dict(tick=row["tick"],time_s=row["time_s"],q_sha256=sim._digest(row["q_rad"]),
                                 **{k:response[k] for k in ("peak_stress_pa","tip_displacement_m","elbow_projection_error_nm")}))
            branches[name] = dict(samples=rows, **pair[name],
                                  peak_stress_pa=max(r["peak_stress_pa"] for r in rows),
                                  peak_tip_m=max(r["tip_displacement_m"] for r in rows))
        worst = {k:max(b[k] for b in branches.values()) for k in
                 ("terminal_error_m","error_integral_m_s","peak_stress_pa","peak_tip_m","peak_abs_holding_nm")}
        candidates.append(dict(change_m=pair["change_m"],design_sha256=pair["design_sha256"],
                               trace_sha256=pair["trace_sha256"],section=props,branches=branches,worst=worst))
    budgets = sorted({c["worst"]["terminal_error_m"] for c in candidates})
    return dict(schema="daedalus.demo_handoff_design_choice.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**h["sources"]},
                **{k:h[k] for k in ("split","demo_id","trajectory_group_id","initial_q_rad","density_kg_m3","payload_kg")},
                candidates=candidates, attained_boundaries=[choose(candidates,b) for b in budgets],
                registered=choose(candidates,h["position_tolerance_m"]),
                caller=None if cap is None else choose(candidates,cap))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal-cap-m",type=float)
    print(json.dumps(study(parser.parse_args().terminal_cap_m),sort_keys=True,indent=2,allow_nan=False))
