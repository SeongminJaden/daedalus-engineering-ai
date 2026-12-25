"""Screen nine deterministic seeds for static holding at the unchanged second bayonet mark."""
from itertools import product
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_second_mark_duration as duration
from . import embodiment_bayonet_posture_choice as roster

source, prep = duration.source, duration.prep
SHA = "53f53b48da87ffe3e8266004ea18a778c3db09ee95a7dc444e22e6885cd1030f"
ARCHIVE = duration.ARCHIVE.with_name("embodiment-bayonet-second-mark-postures-v1.json")


def select(rows):
    passing = [i for i,row in enumerate(rows) if row["status"] == "static_pass"]
    return min(passing,key=lambda i:(rows[i]["change_rad"],i),default=None)


def audit():
    pin = source.radial.previous.pinned
    schedule = pin(duration.ARCHIVE,SHA)
    old = pin(duration.second.ARCHIVE,duration.SHA)
    if (schedule["baseline_sha256"] != duration.SHA or schedule["placement_release"] is not None
            or any(schedule[k]!=old[k] for k in ("request","policy_sha256","start_sha256","task_sha256","identity","limits"))
            or schedule["decision"] != old["second_mark"]["decision"]
            or source.digest(old["start"]) != schedule["start_sha256"]):
        raise ValueError("Changed duration result, task, model or handoff")
    goal = schedule["decision"]["command_m"]
    if goal != old["request"]["goal_xyz"]:
        raise ValueError("Different positioning target")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    if source.transfer.wall.properties(arm)["design_sha256"]!=schedule["identity"]["arm_sha256"]:
        raise ValueError("Changed arm")
    measure = prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    beam = prep.loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    names = [j.name for j in arm.actuated_joints()]
    elbow, wrist = (names.index(j) for j in ("j3_elbow","j5_wrist_pitch"))
    q0 = np.array(old["start"]["q_rad"])
    zeros = np.zeros(6)
    limits = old["limits"]
    parent_ik = old["second_mark"]["ik"]
    rows = []
    for de,dw in product(roster.OFFSETS,repeat=2):
        seed=q0.copy()
        seed[elbow]+=de
        seed[wrist]+=dw
        row=dict(offsets_rad=[de,dw],seed_rad=seed.tolist(),ik=None,loads=None,pairs=None,status="seed_outside_travel")
        rows.append(row)
        if not arm.within_limits(seed,tol=0.):
            continue
        ik=source.radial.bc.solve_position(arm,goal,seed,parent_ik["position_tolerance_m"],
                                            parent_ik["output_limits_nm"],parent_ik["iterations_per_seed"],2700.)
        row.update(ik=ik,status="ik_failed")
        if de==dw==0 and ik!=parent_ik:
            raise ValueError("Original endpoint parity failed")
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            continue
        q=np.array(ik["retarget_q_rad"])
        fk=forward_kinematics(arm,q)
        tau=prep.loaded.payload.torque(arm,q,zeros,zeros,prep.loaded.MASS)
        b=beam.response(arm,section,(q,zeros,zeros),prep.loaded.MASS,tau,elbow)
        pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        if len(pairs)!=10:
            raise ValueError("Incomplete nonadjacent stock pairs")
        peak=float(max(abs(tau)))
        checks=dict(position=math.dist(fk.tool_position(),goal)<=parent_ik["position_tolerance_m"],
                    travel=bool(arm.within_limits(q,tol=0.)),stock=all(p["status"]=="positive_gap" for p in pairs),
                    torque=peak<=limits["torque_cap_nm"],stress=b["peak_stress_pa"]<=limits["stress_limit_pa"],
                    displacement=b["tip_displacement_m"]<=limits["displacement_limit_m"])
        row.update(change_rad=math.dist(q,q0),world_tcp_transform=fk.tool.tolist(),pairs=pairs,checks=checks,
                   loads=dict(torque_nm=tau.tolist(),peak_nm=peak,torque_margin_nm=limits["torque_cap_nm"]-peak,
                              governing_joint=names[np.argmax(abs(tau))],stress_pa=b["peak_stress_pa"],
                              deflection_m=b["tip_displacement_m"]),
                   status="static_pass" if all(checks.values()) else "static_failed")
    return dict(schema="daedalus.bayonet_second_mark_postures.v1",duration_sha256=SHA,baseline_sha256=duration.SHA,
                policy_sha256=schedule["policy_sha256"],task_sha256=schedule["task_sha256"],identity=old["identity"],
                start_sha256=old["start_sha256"],decision=schedule["decision"],position_only=True,limits=limits,
                tolerance_m=parent_ik["position_tolerance_m"],payload_kg=prep.loaded.MASS,
                offsets_rad=list(roster.OFFSETS),baseline_index=4,rows=rows,selected_index=select(rows),
                path=None,dynamic_release=None,contact=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
