"""Equivalent-static clamped forearm response to prescribed rigid joint quintics.

The uniform hollow beam carries its own distributed gravity and rigid translational
and rotary inertia, plus downstream rigid bodies and a TCP point mass. Independent
instantaneous equilibria give axial-plus-biaxial root corner stress and transverse
forearm-end deflection. No root compliance, vibration, material allowable, stress
concentration or deformation feedback is assessed. Displacement is at the forearm tip.
"""
import json
import numpy as np
from . import embodiment_demo_pose_payload as payload
from .embodiment_cartesian_shelf_structure import section
from .embodiment_development_task_structure import beam,wrench

PARENT="embodiment-demo-pose-payload-v1.json"
SHA="2973a9623c076ad9084c81c602a95700cc70ad043b50bde79758901af70cec99"


def response(arm,props,state,mass,torque,elbow):
    load=wrench(arm,*state,mass,payload.TCP)
    diff=abs(load["projected_elbow_output_nm"]-torque[elbow])
    if not np.isfinite(diff) or diff>1e-8:
        raise ValueError("Wrench inconsistent with inverse-dynamics elbow torque")
    result=beam.response(arm,(props["length_m"],props["ei_y_nm2"],props["ei_z_nm2"]),state,mass,load,"effective")
    return dict(**result,root_force_n=load["effective_force_n"],root_moment_nm=load["effective_moment_nm"],
                elbow_projection_error_nm=diff)


def study():
    base=payload.base
    old=payload.load(PARENT,SHA)
    src=payload.load(base.tracking.PARENT,base.tracking.SHA)
    demo=base.tracking.parent.source.demo
    cases=[]
    for control,case in zip(old["cases"],src["cases"],strict=True):
        arm=demo._changed_forearm_length(demo.build_arm(),case["change_m"])
        if demo._digest(arm.model_dump(mode="json"))!=control["design_sha256"] or demo._digest(case["records"])!=control["joint_records_sha256"]:
            raise ValueError("Design or schedule mismatch")
        props=section(arm)
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        rows={str(m):[] for m in payload.MASSES}
        for interval in control["intervals"]:
            if not interval["trace_hashes_by_kg"]:
                continue
            i=interval["interval"]
            rec=case["records"][i:i+2]
            knots=src["knots"][i:i+2]
            q0,q1=[np.array(r["solution"]["q_rad"]) for r in rec]
            dt=knots[1]["t_s"]-knots[0]["t_s"]
            unloaded=base.sample(arm,rec,knots)
            for m,trace in payload.payload_samples(arm,rec,knots,unloaded).items():
                if demo._digest(trace)!=interval["trace_hashes_by_kg"][str(m)]:
                    raise ValueError("Changed source torque trace")
                for point in trace:
                    u=point["fraction"]
                    state=base.state(q0,q1,u,dt)
                    rows[str(m)].append(dict(interval=i,fraction=u,time_s=point["time_s"],
                        **response(arm,props,state,m,point["torque_nm"],elbow)))
        metrics={}
        for m,trace in rows.items():
            metrics[m]=dict(count=len(trace),response_trace_sha256=demo._digest(trace),
                peaks={key:max(trace,key=lambda x:x[key]) for key in ("peak_stress_pa","tip_displacement_m")} if trace else None,
                max_projection_error_nm=max((r["elbow_projection_error_nm"] for r in trace),default=None))
        cases.append(dict(change_m=case["change_m"],design_sha256=control["design_sha256"],section=props,
                          joint_records_sha256=control["joint_records_sha256"],intervals=control["intervals"],metrics_by_kg=metrics))
    return dict(schema="daedalus.demo_pose_beam.v1",sources={PARENT:SHA,**old["sources"]},scope=__doc__,
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],
                density_kg_m3=base.DENSITY,tcp_local_center_m=payload.TCP,grid_points_per_interval=257,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
