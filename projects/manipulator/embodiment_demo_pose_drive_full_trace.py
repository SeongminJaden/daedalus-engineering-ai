"""Sample simultaneous signed shoulder torque and speed on frozen inspection quintics.

Each of three intervals contributes 65 evaluations including both endpoints; internal
knots appear on both adjoining intervals. Nondominated samples maximize both absolute
demand coordinates within one design/load case. Positive axis normalization preserves
that order. The separate 48 V output references do not define a torque-speed envelope.
Thermal duty, electrical power, installation and continuous extrema remain unassessed.
"""
import json
import numpy as np
from . import embodiment_demo_pose_drive_witness as witness

drive=witness.drive
wall=drive.wall
PARENT="embodiment-demo-pose-drive-witness-v1.json"
SHA="3ba8fabe48c3685404d976d3fa41a443ab0b27e666c409d08734f1c29cc3a417"


def traces(arm,route,knots):
    out={m:[] for m in wall.MASSES}
    j=next(i for i,x in enumerate(arm.actuated_joints()) if x.name=="j2_shoulder")
    for i,(a,b) in enumerate(zip(route["records"],route["records"][1:])):
        if any(wall.knot_check(arm,k,r)["status"]!="accepted" for k,r in zip(knots[i:i+2],(a,b),strict=True)):
            raise ValueError("Incomplete or incompatible full-pose schedule")
        q0,q1=[np.asarray(r["solution"]["q_rad"]) for r in (a,b)]
        t0,t1=[k["t_s"] for k in knots[i:i+2]]
        for index,u in enumerate(np.linspace(0.,1.,wall.N)):
            q,v,acc=wall.base.state(q0,q1,u,t1-t0)
            tau=wall.base.inverse_dynamics(arm,q,v,acc,wall.base.DENSITY)
            M,g,c=wall.payload.point_terms(arm,q,v,.25,wall.payload.TCP)
            for mass,total in ((0.,tau),(.25,tau+M@acc+g+c)):
                out[mass].append(dict(interval=i,grid_index=index,time_s=float((1-u)*t0+u*t1),
                                      torque_nm=float(total[j]),speed_rad_s=float(v[j])))
    return out


def study():
    prior=wall.payload.load(PARENT,SHA)
    schedule=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    cases=[]
    for route in schedule["cases"]:
        change=route["change_m"]
        for gauge in (3.,3.5,4.):
            stock=wall.design(change,4)
            arm=wall.section_arm(stock,(50,70,gauge))
            design=wall.demo._digest(arm.model_dump(mode="json"))
            group=[r for r in prior["cases"] if (r["wall_mm"],r["change_m"])==(gauge,change)]
            if (len(group)!=2 or {r["payload_kg"] for r in group}!=set(wall.MASSES)
                    or any(r["design_sha256"]!=design or r["source_joint_records_sha256"]!=wall.demo._digest(route["records"]) for r in group)
                    or prior["knots_sha256"]!=schedule["knots_sha256"]):
                raise ValueError("Source design, load or pose mismatch")
            generated=traces(arm,route,schedule["knots"])
            for source in group:
                rows=generated[source["payload_kg"]]
                retained=[]
                for p in source["retained_points"]:
                    ix=wall.N*p["interval"]+round((wall.N-1)*p["fraction"])
                    r=rows[ix]
                    if (p["time_s"]!=r["time_s"] or p["signed_nm"]!=r["torque_nm"]
                            or abs(p["signed_rad_s"]-r["speed_rad_s"])>1e-14):
                        raise ValueError("Retained synchronous witness not reproduced")
                    retained.append(ix)
                coords=[(abs(r["torque_nm"]),abs(r["speed_rad_s"])) for r in rows]
                front=witness.maximal(coords)
                for pid,part in prior["parts"].items():
                    T,V=part["nominal_torque_nm"],part["nominal_speed_rad_s"]
                    for r,(x,y) in zip(rows,coords,strict=True):
                        r.setdefault("rated_fractions",{})[pid]=[x/T,y/V]
                cases.append(dict(change_m=change,wall_mm=gauge,payload_kg=source["payload_kg"],design_sha256=design,
                    source_joint_records_sha256=source["source_joint_records_sha256"],parent_trace_sha256=source["trace_sha256"],
                    samples=rows,samples_sha256=wall.demo._digest(rows),retained_indices=retained,
                    maximal_sample_indices=front))
    return dict(schema="daedalus.demo_pose_drive_full_trace.v1",scope=__doc__,demo_id=prior["demo_id"],
                split=prior["split"],knots_sha256=prior["knots_sha256"],sources={PARENT:SHA,**prior["sources"]},
                parts=prior["parts"],coordinate_order=prior["coordinate_order"],grid_points_per_interval=wall.N,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
