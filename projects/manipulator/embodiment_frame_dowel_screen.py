"""Feed sealed frame-tagged Cartesian commands into two actual arm geometries."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer
from . import embodiment_dowel_gauge_retarget as dowel
from . import embodiment_frame_demo_adapter as adapter

MODEL=("embodiment-frame-demo-transfer-v1.json","7687399fa1e26c7cbe79fbbf0f3f67589a020cc1c3d3d5101dd2a2b2e4b81430")
FIXTURE=("embodiment-dowel-gauge-retarget-v1.json","4a3cbca8f85693ff867ac88691f7eade4222679a88f7400dc1cb081b20723066")


def choose(cases,method):
    feasible=[c for c in cases if len(c["marks"])==2 and all(
        r["decisions"][method]["status"]=="static_pass" for r in c["marks"])]
    return min(feasible,key=lambda c:(c["mass_kg"],c["length_case"]))["length_case"] if feasible else None


def audit():
    frozen,fixture,ref=map(dowel.io.pinned,(MODEL,FIXTURE,dowel.source.NOMINAL))
    model=frozen["model"]
    fs=frozen["evaluation_frame"]
    rot,offset=adapter.frame(fs)
    if (adapter.fmt.digest(model["body"])!=model["sha256"] or fixture["caps"]!=ref["caps"]
            or fixture["source_sha256"].get(dowel.source.NOMINAL[0])!=dowel.source.NOMINAL[1]
            or fixture["seed_rad"]!=ref["release"]["q_rad"] or fixture["payload_kg"]!=ref["payload_kg"]):
        raise ValueError("Changed seed, cap or checkpoint")
    bc,geo=dowel.sim.source.radial.bc,dowel.sim.source.transfer.wall
    seed=fixture["seed_rad"]
    cases=[]
    for name,change in dowel.LENGTHS:
        control,=(c for c in fixture["cases"] if c["length_case"]==name)
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),change),tuple(ref["section_mm"]))
        props=geo.properties(arm)
        tool=forward_kinematics(arm,seed).tool_position().tolist()
        mass=ref["identity"]["mass_kg"]+props["beam"]["mass_kg"]-ref["properties"]["beam"]["mass_kg"]
        if (props["design_sha256"]!=control["design_sha256"] or tool!=control["seed_tcp_m"]
                or not math.isclose(mass,control["modeled_mass_kg"],abs_tol=1e-12,rel_tol=0)):
            raise ValueError("Different morphology")
        stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        local_tool=(1000*(rot.T@(np.asarray(tool)-offset))).tolist()
        marks=[]
        for target in fixture["goals_m"]:
            local_goal=(1000*(rot.T@(np.asarray(target)-offset))).tolist()
            commands=adapter.predict(model,local_tool,local_goal,fs)
            results={}
            decisions={}
            for method,command in commands.items():
                key=adapter.fmt.digest([props["design_sha256"],seed,target,command]) if command is not None else None
                if key is not None and key not in results:
                    ik=bc.solve_position(arm,command,seed,.0001,[4.]*6,70,2700.)
                    endpoint=None
                    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                        endpoint=dowel.endpoint(arm,props,stock,ik["retarget_q_rad"],target,mass,ref)
                    results[key]=dict(command_m=command,solver=ik,endpoint=endpoint)
                status="abstained"
                if key is not None:
                    post=results[key]["endpoint"]
                    status="ik_failed" if post is None else "static_pass" if post["eligible"] else "static_fail"
                decisions[method]=dict(status=status,assessment=key)
            marks.append(dict(target_m=target,local_target_mm=local_goal,decisions=decisions,assessments=results))
        cases.append(dict(length_case=name,design=props["design_sha256"],mass_kg=mass,tool_m=tool,
                          forearm_length_m=props["beam"]["length_m"],local_tool_mm=local_tool,marks=marks))
    return dict(schema="daedalus.frame_dowel_screen.v1",sources=dict((MODEL,FIXTURE,dowel.source.NOMINAL)),
                model=model["sha256"],frame=fs,seed_rad=seed,caps=ref["caps"],payload_kg=ref["payload_kg"],
                cases=cases,minimum_mass_static={k:choose(cases,k) for k in ("hull","radial")},
                scope="Two reused dowel targets queried independently from one common joint seed (different initial TCPs). "
                "Known frame supplied synthetically. Position-only IK and loaded stationary endpoint/ten-pair stock checks. "
                "Identical commands share one assessment per arm/mark. No motion, bore-axis orientation, contact or hardware test.")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
