"""Compare three discrete wall gauges at fixed length and payload on the timed inspection task.

Minimize peak absolute shoulder torque, root corner stress and forearm-end displacement
without weights. Only complete sampled routes enter comparisons. These comparisons
do not establish a continuous Pareto curve or material or actuator acceptability.
"""
import json
from . import embodiment_demo_pose_wall as wall

SOURCE="embodiment-demo-pose-wall-v1.json"
SHA="8cdbef7372528c4efa72c7e6af557bd55ba7b28ef25a35e8dcd139fe94f0d7b2"
OBJECTIVES=("shoulder_abs_nm","peak_stress_pa","tip_displacement_m")


def comparison(cases,mass):
    candidates=[]
    for c in cases:
        record=c["by_mass_kg"][str(mass)]
        values=None
        if record["count"]==3*wall.N and all(k["status"]=="accepted" for k in c["knot_checks"]):
            values=[record["peaks"][k][k] for k in OBJECTIVES]
        candidates.append(dict(wall_mm=c["wall_mm"],mass_kg=c["section"]["mass_kg"],design_sha256=c["design_sha256"],
                               trace_sha256=record["trace_sha256"],objective_values=values))
    for candidate in candidates:
        v=candidate["objective_values"]
        candidate["dominated_by_mm"]=None if v is None else [
            other["wall_mm"] for other in candidates if (w:=other["objective_values"]) is not None
            and all(a<=b for a,b in zip(w,v,strict=True)) and any(a<b for a,b in zip(w,v,strict=True))]
    return dict(payload_kg=mass,candidates=candidates,
                nondominated_gauges_mm=[c["wall_mm"] for c in candidates if c["dominated_by_mm"]==[]])


def study():
    old=wall.payload.load(SOURCE,SHA)
    src=wall.payload.load(wall.base.tracking.PARENT,wall.base.tracking.SHA)
    designs=[]
    groups=[]
    for case in src["cases"]:
        change=case["change_m"]
        records_sha=wall.demo._digest(case["records"])
        controls={c["wall_mm"]:c for c in old["cases"] if c["change_m"]==change}
        for gauge in (3,4):
            c=controls[gauge]
            arm=wall.design(change,gauge)
            if (c["source_joint_records_sha256"]!=records_sha or
                    c["design_sha256"]!=wall.demo._digest(arm.model_dump(mode="json"))):
                raise ValueError("Control design or schedule differs")
        arm=wall.section_arm(wall.design(change,4),(50,70,3.5))
        middle=dict(wall_mm=3.5,change_m=change,source_joint_records_sha256=records_sha,
                    stock_sha256=controls[4]["design_sha256"],**wall.evaluate(arm,case,src["knots"]))
        designs.append(middle)
        groups.extend(dict(change_m=change,**comparison([controls[3],middle,controls[4]],m)) for m in wall.MASSES)
    return dict(schema="daedalus.demo_pose_midwall.v1",scope=__doc__,sources={SOURCE:SHA,**old["sources"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],
                grid_points_per_interval=wall.N,objectives_minimize=OBJECTIVES,new_designs=designs,comparisons=groups)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
