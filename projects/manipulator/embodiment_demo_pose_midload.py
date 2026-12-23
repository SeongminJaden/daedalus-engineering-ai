"""Independent 125 g point-load replay on the six archived synthetic inspection arms.

All masses, joint quintics, timestamps and beam boundaries follow the parent design
comparison. The midpoint shoulder torque is checked against the signed endpoint average
at each sample; stress and tip displacement come directly from the distributed beam.
Five unweighted objectives describe sampled demand, without material or actuator ratings.
"""
import json
import math
import numpy as np
from . import embodiment_demo_pose_drive_frontier as prior

wall=prior.wall
PARENT="embodiment-demo-pose-drive-frontier-v1.json"
SHA="71707785656aba219a20521f92eb89df86896aef9c8112bfe84a85538e9357c6"
MASS=.125


def evaluate(arm,route,knots,ends):
    props=wall.beam.section(arm)
    checks=[wall.knot_check(arm,k,r) for k,r in zip(knots,route["records"],strict=True)]
    if any(c["status"]!="accepted" for c in checks):
        raise ValueError("Invalid archived pose")
    rows=[]
    max_diff=0.
    for i,(a,b) in enumerate(zip(checks,checks[1:])):
        q0,q1=np.array(a["q_rad"]),np.array(b["q_rad"])
        t0,t1=[k["t_s"] for k in knots[i:i+2]]
        for n,u in enumerate(np.linspace(0.,1.,wall.N)):
            q,v,acc=wall.base.state(q0,q1,u,t1-t0)
            tau=wall.base.inverse_dynamics(arm,q,v,acc,wall.base.DENSITY)
            inertia,g,bias=wall.payload.point_terms(arm,q,v,MASS,wall.payload.TCP)
            tau=tau+inertia@acc+g+bias
            time=float((1-u)*t0+u*t1)
            lo,hi=[e["samples"][len(rows)] for e in ends]
            if any((r["interval"],r["grid_index"],r["time_s"],r["speed_rad_s"])!=(i,n,time,float(v[1])) for r in (lo,hi)):
                raise ValueError("Endpoint sample clock or speed differs")
            diff=abs(tau[1]-(lo["torque_nm"]+hi["torque_nm"])/2)
            if not math.isfinite(diff) or diff>1e-11:
                raise ValueError("Midpoint torque inconsistent with fixed-state endpoint loads")
            max_diff=max(max_diff,float(diff))
            beam=wall.beam.response(arm,props,(q,v,acc),MASS,tau,2)
            rows.append(dict(interval=i,grid_index=n,time_s=time,shoulder_torque_nm=float(tau[1]),
                             shoulder_speed_rad_s=float(v[1]),peak_stress_pa=beam["peak_stress_pa"],
                             tip_displacement_m=beam["tip_displacement_m"]))
    fields=("shoulder_torque_nm","shoulder_speed_rad_s","peak_stress_pa","tip_displacement_m")
    witnesses=[max(range(len(rows)),key=lambda i:abs(rows[i][key])) for key in fields]
    return dict(section=props,samples=rows,samples_sha256=wall.demo._digest(rows),peak_indices=witnesses,
                max_endpoint_midpoint_error_nm=max_diff,objective_values=[props["mass_kg"]]+
                [abs(rows[ix][key]) for ix,key in zip(witnesses,fields,strict=True)])


def study():
    parent=wall.payload.load(PARENT,SHA)
    trace=wall.payload.load(prior.TRACE,prior.SHA)
    schedule=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    if not parent["knots_sha256"]==trace["knots_sha256"]==schedule["knots_sha256"]:
        raise ValueError("Task knot digest mismatch")
    cases=[]
    for route in schedule["cases"]:
        change=route["change_m"]
        for gauge in (3,3.5,4):
            stock=wall.design(change,4)
            arm=wall.section_arm(stock,(50,70,gauge))
            ident=wall.demo._digest(arm.model_dump(mode="json"))
            ends=[]
            links=[]
            for mass in wall.MASSES:
                e=next(t for t in trace["cases"] if t["design_sha256"]==ident and t["payload_kg"]==mass)
                g=next(g for g in parent["groups"] if g["payload_kg"]==mass)
                c=next(c for c in g["candidates"] if c["design_sha256"]==ident)
                if (wall.demo._digest(e["samples"])!=e["samples_sha256"] or e["samples_sha256"]!=c["shoulder_samples_sha256"]
                        or e["parent_trace_sha256"]!=c["structural_load_trace_sha256"] or
                        e["source_joint_records_sha256"]!=wall.demo._digest(route["records"])):
                    raise ValueError("Endpoint trace or schedule digest mismatch")
                ends.append(e)
                links.append(dict(payload_kg=mass,shoulder_samples_sha256=e["samples_sha256"],
                                  structural_load_trace_sha256=e["parent_trace_sha256"],objective_values=c["objective_values"]))
            result=evaluate(arm,route,schedule["knots"],ends)
            for idx in (0,2):
                if not all(x["objective_values"][idx]==result["objective_values"][idx] for x in links):
                    raise ValueError("Changed fixed mass or speed objective")
            cases.append(dict(change_m=change,wall_mm=gauge,design_sha256=ident,
                source_joint_records_sha256=wall.demo._digest(route["records"]),endpoint_controls=links,**result))
    return dict(schema="daedalus.demo_pose_midload.v1",scope=__doc__,sources={PARENT:SHA,**parent["sources"]},
                demo_id=parent["demo_id"],split=parent["split"],knots_sha256=parent["knots_sha256"],payload_kg=MASS,
                tcp_local_center_m=wall.payload.TCP,grid_points_per_interval=wall.N,minimize=prior.OBJECTIVES,
                nondominated_designs=prior.frontier.rank(cases),cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
