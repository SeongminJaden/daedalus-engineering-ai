"""Finite-grid check of the repaired-minus-original base effect, with fixed 20 Hz control.

Reuse the measured 400 Hz archive. Each isolated worker runs the original
simulator function, changing only its midpoint substep count. Recompute
feedback from the evolving plant state; preserve each branch's initial state
and all left-knot reference inputs. Torque differences compare actual modeled
commands on the common command clock. Timings and hardware are not certified.
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from unittest.mock import patch

import numpy as np

from . import embodiment_demo_handoff_reference_feedback as baseline

SOURCE = ("embodiment-demo-handoff-reference-feedback-v1.json",
          "a6be3ab4e35c1ad4df02cc4aa0b741a29c28b014bc7e9405c23617472ec00c6c")
RATES = (400,800,1600)
prior = baseline.demand.contract.grid.repair.source.choice.prior


def replay(name,height,hz,refs,goals,controller_sha,plant_sha):
    if hz not in RATES[1:]:
        raise ValueError("Unregistered refinement rate")
    controller = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
    plant = controller.model_copy(deep=True)
    plant.link("base_column").genome.section.outer_height_m=height/1000
    if [prior.sim._digest(m.model_dump(mode="json")) for m in (controller,plant)]!=[controller_sha,plant_sha]:
        raise ValueError("Unexpected controller or plant model")
    # Each worker owns its module instance. Restore the registered setting
    # after one call, including when a simulation fails.
    with patch.object(baseline,"SUBSTEPS",hz//20):
        result = baseline.run(controller,plant,refs,goals)
    return dict(plant_sha256=plant_sha,**result)


def difference(left,right):
    n = min(len(left["rows"]),len(right["rows"]))
    pairs = list(zip(left["rows"][:n],right["rows"][:n],strict=True))
    if any((a["tick"],a["time_s"],a["goal_m"])!=(b["tick"],b["time_s"],b["goal_m"]) for a,b in pairs):
        raise ValueError("Different controller clocks or goals")
    terminal = None if left["failure"] or right["failure"] else right["terminal_task_error_m"]-left["terminal_task_error_m"]
    commands = [np.subtract(b["command"]["applied_nm"],a["command"]["applied_nm"])
                for a,b in pairs if a["command"] is not None and b["command"] is not None]
    return dict(terminal_task_error_delta_m=terminal,common_knots=n,common_commands=len(commands),
                max_abs_task_error_delta_m=max(abs(a["task_error_m"]-b["task_error_m"]) for a,b in pairs),
                max_abs_applied_delta_by_joint_nm=np.max(abs(np.asarray(commands)),axis=0).tolist() if commands else None)


def study():
    source = prior.load(*SOURCE)
    inputs = prior.load(*baseline.SOURCE)
    if (source["plant_hz"],source["control_hz"],source["kp"],source["kd"],source["limit_nm"])!=(400,20,36.,12.,10.):
        raise ValueError("Different source protocol")
    cases = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        jobs = {}
        for name,branch in source["branches"].items():
            refs = inputs["branches"][name]["rows"]
            if prior.sim._digest(refs)!=branch["reference_sha256"]:
                raise ValueError("Different reference")
            cases[name] = {}
            for height,old in zip(source["model_order_height_mm"],branch["runs"],strict=True):
                cases[name][height] = {400:old}
                for hz in RATES[1:]:
                    job = pool.submit(replay,name,height,hz,refs,[r["goal_m"] for r in old["rows"]],
                                      source["controller_sha256"],old["plant_sha256"])
                    jobs[job] = (name,height,hz)
        for job in as_completed(jobs):
            name,height,hz = jobs[job]
            cases[name][height][hz] = job.result()
            print(f"Completed {name} {height} mm {hz} Hz",file=sys.stderr,flush=True)
    branches = {}
    for name,by_height in cases.items():
        branches[name] = dict(reference_sha256=source["branches"][name]["reference_sha256"],by_height_mm=by_height,
            base_effect_by_hz={rate:difference(by_height[90][rate],by_height[150][rate]) for rate in RATES},
            refinement_by_height_mm={h:[difference(runs[a],runs[b]) for a,b in zip(RATES,RATES[1:])]
                                     for h,runs in by_height.items()})
    return dict(schema="daedalus.demo_handoff_feedback_refinement.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**source["sources"]},
                plant_rates_hz=RATES,branches=branches,**{k:source[k] for k in ("control_hz","controller_sha256","kp","kd","limit_nm",
                "density_kg_m3","payload_kg","joint_names","split","trajectory_group_id","clone_outside_hull_updates")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
