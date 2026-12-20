"""Verify nominal riser commands and screen prescribed, loaded rigid output torque before control."""
import json

import numpy as np
from scipy.interpolate import CubicHermiteSpline

from core.assembly import geometric_jacobian
from . import embodiment_transfer_qualification as qualification
from .embodiment_fixture_feedforward import commands
from .embodiment_fixture_gravity import knot
from .embodiment_fixture_section_screen import section_arm
from .embodiment_fixture_slope_load import analyze
from .embodiment_fixture_slopes import extrema, task_twist
from .embodiment_fixture_tcp import sample

fixture = qualification.fixture
QUAL = "embodiment-transfer-qualification-v1.json"
QUAL_SHA = "79474be44696684db7603d72aada66af593f9c1a069444c869360b92f0976c23"
FEED = "embodiment-fixture-feedforward-v1.json"
IK = "embodiment-fixture-ik-v1.json"


def corrected(arm, reference, knots, mass, com):
    gravity = []
    for k in knots:
        if not k["solved"]:
            raise ValueError("Unsolved qualification knot")
        q = k["q_rad"]
        gravity.append(dict(index=k["index"], solved=True, **sample(arm,q,knot(arm,q,mass,com))))
    return qualification.solve_path(arm, commands(reference, gravity))


def command(arm, path, protocol, reference):
    if not path["kinematic_pass"]:
        return dict(status="excluded_by_qualification")
    ctrl, rules = protocol["controller"], protocol["qualification"]
    target = path["reference"]
    knots = corrected(arm, target, path["waypoints"], ctrl["nominal_payload_kg"], ctrl["known_payload_center_tool_m"])
    result = dict(command_ik=knots)
    if not all(k["solved"] for k in knots):
        return dict(**result, status="unresolved_compensated_ik")
    times = np.linspace(0.,reference["transfer_s"],len(knots))
    q = np.array([k["q_rad"] for k in knots])
    try:
        rates = np.array([np.linalg.solve(geometric_jacobian(arm,p),task_twist(target[0],target[-1],t/times[-1],times[-1]))
                          for p,t in zip(q,times,strict=True)])
    except np.linalg.LinAlgError:
        return dict(**result,status="singular_command_jacobian")
    spline = CubicHermiteSpline(times,q,rates)
    rows = []
    for axis,joint in enumerate(arm.actuated_joints()):
        b = np.array([extrema(spline.c[:,i,axis],h) for i,h in enumerate(np.diff(times))])
        lo, hi = float(b[:,0].min()),float(b[:,0].max())
        speed,acc = np.abs(b[:,1:]).max(axis=(0,2)).tolist()
        rows.append(dict(joint=joint.name,min_q_rad=lo,max_q_rad=hi,speed_rad_s=speed,acceleration_rad_s2=acc,
                         passes=joint.lower_limit<=lo<=hi<=joint.upper_limit and speed<=rules["speed_limit_rad_s"]
                         and acc<=rules["acceleration_limit_rad_s2"]))
    return dict(**result,status="pass" if all(r["passes"] for r in rows) else "joint_limit_failure",
                times_s=times.tolist(), rates_rad_s=rates.tolist(),joints=rows,
                sites=(len(times)-1)*(rules["sampled_load_subdivisions_per_segment"]+1))


def verify_development(arm, protocol, role):
    feed = fixture.load(FEED,protocol["source_sha256"][FEED])
    prior = fixture.load(IK, feed["ik_sha256"])
    ctrl = protocol["controller"]
    checks=[]
    for p in prior["tasks"]:
        old, = (r for r in feed["cases"] if r["task_sha256"]==p["task_sha256"] and r["role"]==role and
                r["payload_kg"]==ctrl["nominal_payload_kg"])
        design, = (d for d in p["designs"] if d["role"]==role and d["design_sha256"]==old["design_sha256"])
        computed=corrected(arm,p["reference"],design["waypoints"],ctrl["nominal_payload_kg"],ctrl["known_payload_center_tool_m"])
        delta=max(abs(a-b) for k,stored in zip(computed,old["command_ik"],strict=True)
                  for a,b in zip(k["q_rad"],stored["q_rad"],strict=True))
        if delta>1e-10 or not all(k["solved"] for k in computed):
            raise ValueError("Nominal commands differ from the development control")
        checks.append(dict(task_id=p["task_id"],max_command_joint_difference_rad=delta))
    return checks


def study():
    m,protocol=qualification.assets()
    archive=fixture.load(QUAL, QUAL_SHA)
    if archive["spec_sha256"]!=m["spec_sha256"] or archive["protocol_sha256"]!=protocol["protocol_sha256"]:
        raise ValueError("Qualification mismatch")
    (role,choice,arm), = (t for t in qualification.frozen_arms() if t[0]=="candidate")
    if choice["design_sha256"]!=archive["reference_candidate_sha256"]:
        raise ValueError("Reference design mismatch")
    verified=verify_development(arm,protocol,role)
    ctrl,rules=protocol["controller"],protocol["qualification"]
    cases=protocol["evaluation_cells_per_target"]
    stations=[]
    for task,path in zip(m["tasks"],archive["tasks"],strict=True):
        if path["task_sha256"]!=task["task_sha256"]:
            raise ValueError("Qualification task mismatch")
        cmd=command(arm,path,protocol,m["reference"])
        screens=[]
        conditions=[]
        for wall in sorted({c["physical_wall_mm"] for c in cases}):
            by_mass=[]
            if cmd["status"]=="pass":
                plant=section_arm(arm,(*protocol["embodiment"]["forearm_outer_width_height_mm"],wall))
                for mass in (ctrl["nominal_payload_kg"], ctrl["physical_payload_kg_for_evaluator"]):
                    check=analyze(plant,np.array([r["q_rad"] for r in cmd["command_ik"]]),np.array(cmd["times_s"]),
                                  np.array(cmd["rates_rad_s"]),mass,ctrl["known_payload_center_tool_m"],
                                  rules["output_limits_nm"],rules["sampled_load_subdivisions_per_segment"],cmd)
                    by_mass.append(dict(payload_kg=mass,**{k:v for k,v in check.items() if k!="internal_knots"},
                                        internal_knot_jumps_checked=len(check["internal_knots"])))
            passed=cmd["status"]=="pass" and all(r["passes"] for r in by_mass)
            screens.append(dict(physical_wall_mm=wall,status="pass" if passed else
                                "sampled_torque_failure" if by_mass else "unassessed",loads=by_mass))
            conditions.extend(dict(**c,status="eligible" if passed else "excluded",
                                   reason=None if passed else cmd["status"] if not by_mass else "sampled_torque_failure")
                              for c in cases if c["physical_wall_mm"]==wall)
        stations.append(dict(task_id=task["task_id"],task_sha256=task["task_sha256"],command=cmd,
                             physical_load_screens=screens,conditions=conditions))
    n=sum(len(t["conditions"]) for t in stations)
    passed=sum(c["status"]=="eligible" for t in stations for c in t["conditions"])
    return dict(schema="daedalus.transfer_commands.v1",source_sha256={QUAL:QUAL_SHA,qualification.MANIFEST:qualification.MANIFEST_SHA,
                fixture.PROTOCOL:fixture.PROTOCOL_SHA,FEED:protocol["source_sha256"][FEED]},development_control=verified,
                stations=stations,assigned_cases=n,eligible_cases=passed,excluded_cases=n-passed,controller_cases_executed=0,
                scope="Frozen reference-arm compensation at 0.50 kg only; true wall geometry and the 0.55 kg point load "
                      "enter evaluator screening. Sampled ideal rigid transfer output torques, both accelerations at "
                      "each internal knot. Encoder origin and model assignment affect feedback only. "
                      "No tracking, elastic response, dwell or continuous torque qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
