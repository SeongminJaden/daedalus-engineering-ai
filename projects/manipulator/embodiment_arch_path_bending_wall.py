"""Paired loaded wall trade on one archived arch action and two forearm lengths.

Four thinner models replay their saved matched-feedback torques; 4 mm controls
reuse the verified 250 g bending traces. The geometric reference and time schedule
are fixed within arm length. Only the terminal rigid/estimated goal uses the
registered 1 mm criterion. Sampled tracking error, stress and mass are descriptive.
"""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_path_bending_payload as load

PARENT = "embodiment-arch-path-bending-payload-v1.json"
SHA = "941cabaf942adddd634de04c13c8861d1bcd15a94cc6ee979c46aeeb0f92c804"
MASS = .25


def study():
    walls = load.walls
    digest = walls.fixed.bc._digest
    saved = walls.fixed.load(PARENT,SHA)
    coarse = walls.fixed.load(load.PARENT,load.SHA)
    src = walls.fixed.load(load.terminal.coverage.SOURCE,load.terminal.coverage.SHA)
    route_key = walls.grid.base.stock.SOURCE
    route = walls.fixed.load(*route_key)
    refs = walls.fixed.load(*walls.prior.SOURCE)
    if any(saved[key] != src[key] for key in ("task","checkpoint_file_sha256","contract_sha256","protocol")):
        raise ValueError("Task or controller mismatch")
    results = []
    for parent in saved["cases"]:
        change = parent["forearm_change_m"]
        frozen, = [p for p in src["pairs"] if p["forearm_change_m"] == change]
        target, = [r for r in frozen["rows"] if r["name"] == saved["target_name"]]
        actions, = [p for p in refs["pairs"] if p["pair_id"] == frozen["pair_id"]]
        action, = [r for r in actions["rows"] if r["name"] == target["name"]]
        clock, = [c for c in coarse["cases"] if c["design_sha256"] == parent["design_sha256"]]
        if (digest(action["trial"]) != parent["trial_sha256"] or digest(clock["samples"]) != parent["reference_125g_samples_sha256"]
                or any(target[k] != parent[k] for k in ("goal_m","target_sha256","trial_sha256","response_sha256"))):
            raise ValueError("Action or reference differs")
        q0,q1 = [np.array(r["retained_q_rad"]) for r in action["trial"]["rows"]]
        dt = target["duration_s"]
        for gauge in (3,3.5,4):
            arm = walls.model(change,route["extension_local_x_m"],gauge)
            model = target["walls"][str(gauge)]
            design_sha = digest(arm.model_dump(mode="json"))
            if design_sha != model["design_sha256"] or load.dyn.structure.section(arm) != model["section"]:
                raise ValueError("Plant or section differs")
            for r in clock["samples"]:
                qr,_,_ = load.dyn.base.retime.policy.segments.quintic(q0,q1,r["time_s"]/dt,dt)
                if forward_kinematics(arm,qr).tool_position().tolist() != r["reference_tcp_m"]:
                    raise ValueError("Wall changed the geometric reference")
            execution, = [s["execution"] for s in model["scenarios"] if s["payload_kg"] == MASS]
            if gauge == 4:
                run, = [r for r in parent["runs"] if r["payload_kg"] == MASS]
            else:
                run = load.replay(arm,execution,MASS,clock,parent["goal_m"])
            if (digest(execution["commands"]) != run["commands_sha256"] or digest(run["samples"]) != run["samples_sha256"]
                    or math.dist(run["samples"][-1]["rigid_tcp_m"],execution["terminal_tcp_m"]) > 1e-12):
                raise ValueError("Command or replay mismatch")
            rows = run["samples"]
            peaks = {k:max(range(len(rows)),key=lambda i:rows[i][k]) for k in
                     ("estimated_path_error_m","bending_change_m","peak_stress_pa","tip_displacement_m")}
            tol = src["protocol"]["goal_tolerance_m"]
            results.append(dict(forearm_change_m=change,wall_mm=gauge,design_sha256=design_sha,
                                forearm_mass_kg=model["section"]["mass_kg"],seed_sha256=parent["seed_sha256"],
                                target_sha256=parent["target_sha256"],trial_sha256=parent["trial_sha256"],
                                response_sha256=parent["response_sha256"],run=run,peak_indices=peaks,
                                terminal_bending_change_m=run["estimated_goal_error_m"]-run["rigid_goal_error_m"],
                                rigid_goal_pass=run["rigid_goal_error_m"]<=tol,estimated_goal_pass=run["estimated_goal_error_m"]<=tol))
    return dict(schema="daedalus.arch_path_bending_wall.v1",scope=__doc__,sources={PARENT:SHA,**saved["sources"]},
                **{k:saved[k] for k in ("task","checkpoint_file_sha256","contract_sha256","protocol","target_name")},
                payload_kg=MASS,cases=results)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
