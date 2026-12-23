"""Matched payload at fixed zero-load timing on four previously issued primary actions."""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from . import embodiment_arch_issued_action_feedback as prior

SOURCE = ("embodiment-arch-issued-action-feedback-v1.json",
          "b326bdd90c0b9c0d7bdbe55386dfad811a1c22690d4acda92e6e5596dbe7ed16")
MASSES = (0., .125, .25)
dyn = prior.timing.dyn


def loaded_run(arm, row, mass):
    trial, dt = row["trial"], row["duration_s"]
    run = dyn.simulate(arm, trial, dt, mass)
    run["peak_absolute_applied_nm"] = np.max(np.abs([c["applied_nm"] for c in run["commands"]]),axis=0).tolist()
    run.update(terminal_tcp_m=None,command_error_m=None,reference_joint_endpoint_fk_error_m=None)
    if run["failure"] is not None:
        return run
    q = np.asarray(trial["rows"][0]["retained_q_rad"])
    v = np.zeros_like(q)
    torques = {c["time_s"]:np.asarray(c["applied_nm"]) for c in run["commands"]}
    clock = sorted({dt,*torques,*(i/800 for i in range(math.ceil(dt*800)))})
    solve = partial(dyn.point.acceleration,delta=0.,payload_kg=mass)
    for t,end in zip(clock,clock[1:]):
        if t in torques:
            applied = torques[t]
        q,v = dyn.point.fb.midpoint_step(arm,q,v,applied,end-t,plant_acceleration=solve)
    final = forward_kinematics(arm,q).tool_position()
    if not math.isclose(math.dist(final,row["goal_m"]),run["sites"][-1]["error_m"],abs_tol=1e-12,rel_tol=0):
        raise ValueError("Loaded command-history playback differs from simulated goal error")
    reference = forward_kinematics(arm,trial["rows"][-1]["retained_q_rad"]).tool_position()
    run.update(terminal_tcp_m=final.tolist(),command_error_m=math.dist(final,row["command_target_m"]),
               reference_joint_endpoint_fk_error_m=math.dist(final,reference))
    return run


def study():
    grid = prior.lineage.support.grid
    fixed = grid.fixed
    source = fixed.load(*SOURCE)
    registry = fixed.load(*prior.lineage.MAP)
    route_file = grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if (source["sources"][prior.lineage.MAP[0]] != prior.lineage.MAP[1] or source["sources"][route_file[0]] != route_file[1]
            or source["task"] != registry["task"] or source["task"]["split"] != "held_out"
            or source["contract_sha256"] != fixed.bc._digest(registry["policy"])):
        raise ValueError("Source registration or task split differs")
    pairs = []
    for pair in source["pairs"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),pair["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        if fixed.bc._digest(arm.model_dump(mode="json")) != pair["design_sha256"]:
            raise ValueError("Plant model differs from baseline")
        registered, = (c for c in registry["cases"] if c["design_sha256"] == pair["design_sha256"])
        rows = []
        for row, site in zip(pair["rows"],registered["sites"],strict=True):
            if row["target_sha256"] != site["target_sha256"] or row["gate"] != site["status"]:
                raise ValueError("Changed target or gate")
            record = {k:row[k] for k in ("name","target_sha256","goal_m","gate","response_sha256","duration_s")}
            rows.append(record)
            record["scenarios"] = None
            if row["gate"] == "abstained":
                if site["response"] is not None or row["execution"] is not None:
                    raise ValueError("Unexpected abstention action")
                continue
            if (fixed.bc._digest(site["response"]) != row["response_sha256"] or
                    fixed.bc._digest(row["trial"]) != row["trial_sha256"]):
                raise ValueError("Wrong reference or response")
            record.update(trial_sha256=row["trial_sha256"], command_target_m=row["command_target_m"], scenarios=[])
            for mass in MASSES:
                if row["duration_s"] is None:
                    run = None
                else:
                    run = row["execution"] if mass == 0 else loaded_run(arm,row,mass)
                record["scenarios"].append(dict(payload_kg=mass,execution=run))
        pairs.append(dict(**{k:pair[k] for k in ("pair_id","design_sha256","seed_sha256","forearm_change_m")},rows=rows))
    protocol = {k:v for k,v in source["protocol"].items() if k != "payload_kg"}
    return dict(schema="daedalus.arch_issued_payload.v1",sources=dict([SOURCE,prior.lineage.MAP,route_file]),
                task=source["task"],contract_sha256=source["contract_sha256"],checkpoint_file_sha256=source["checkpoint_file_sha256"],
                protocol=dict(**protocol,payloads_kg=MASSES,tcp_local_com_m=dyn.TCP,gravity_base_m_s2=gravity_vector().tolist()),
                pairs=pairs,scope="Synthetic point mass at the TCP origin; zero intrinsic inertia and no separate applied "
                      "couple. Matched controller and plant include mass, velocity-dependent and gravity terms. The beam "
                      "uses effective gravity and inertial force from this same load. Both designs and all masses use "
                      "the original zero-load paired duration per target. No new policy inference, retiming, electrical "
                      "motor rating, material allowable, contact or hardware validation.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
