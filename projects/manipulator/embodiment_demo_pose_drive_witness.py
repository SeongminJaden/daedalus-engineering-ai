"""Synchronous shoulder demand at retained stress, deflection and torque peak witnesses.

The archived 65-point interval traces contain 195 evaluations per case, but only
three peak records survive serialization. Reconstruct signed shoulder speed at those
exact phases from the archived rest-to-rest quintics. Maximal points maximize observed
absolute torque and speed and describe only the retained witness subset. Independent
whole-route scalar maxima do not constitute an observed pair, motor curve or rating.
"""
import json
import math
from . import embodiment_demo_pose_drive as drive

PARENT="embodiment-demo-pose-drive-v1.json"
SHA="ff0a7979f773d9048b0e0b5e16a3b57acf94a01bd834193f67ee8635b213b7c4"


def maximal(coords):
    return [i for i,(x,y) in enumerate(coords)
            if not any(a>=x and b>=y and (a>x or b>y) for a,b in coords)]


def points(metric,records,knots):
    saved={}
    for label,w in metric["peaks"].items():
        i,u=w["interval"],w["fraction"]
        a,b=[s["solution"]["q_rad"][1] for s in records[i:i+2]]
        t0,t1=[k["t_s"] for k in knots[i:i+2]]
        if not (0<=u<=1 and 64*u==int(64*u) and math.isclose(w["time_s"],(1-u)*t0+u*t1,rel_tol=0,abs_tol=1e-14)
                and abs(w["shoulder_signed_nm"])==w["shoulder_abs_nm"]):
            raise ValueError("Inconsistent archived witness")
        point=dict(interval=i,fraction=u,time_s=w["time_s"],signed_nm=w["shoulder_signed_nm"],
                   signed_rad_s=30*u**2*(1-u)**2*(b-a)/(t1-t0))
        key=i,u
        if key in saved and saved[key][0]!=point:
            raise ValueError("Contradictory records for one grid point")
        saved.setdefault(key,(point,[]))[1].append(label)
    return [dict(**p,peak_labels=labels,abs_nm=abs(p["signed_nm"]),abs_rad_s=abs(p["signed_rad_s"]))
            for _,(p,labels) in sorted(saved.items())]


def study():
    load=drive.wall.payload.load
    src=load(PARENT,SHA)
    endpoints=load(drive.mid.SOURCE,drive.mid.SHA)
    middle=load(drive.PARENT,drive.SHA)
    route=load(drive.wall.base.tracking.PARENT,drive.wall.base.tracking.SHA)
    designs={c["design_sha256"]:c for c in endpoints["cases"]+middle["new_designs"]}
    cases=[]
    for old in src["cases"]:
        design=designs[old["design_sha256"]]
        trajectory=next(c for c in route["cases"] if c["change_m"]==old["change_m"])
        metric=design["by_mass_kg"][str(old["payload_kg"])]
        if (design["source_joint_records_sha256"]!=drive.wall.demo._digest(trajectory["records"])
                or metric["trace_sha256"]!=old["trace_sha256"] or route["knots_sha256"]!=src["knots_sha256"]):
            raise ValueError("Incompatible trajectory lineage")
        rows=points(metric,trajectory["records"],route["knots"])
        peak=old["shoulder_torque_witness"]
        if not any((r["time_s"],r["signed_nm"])==(peak["time_s"],peak["signed_nm"]) for r in rows):
            raise ValueError("Peak torque witness differs from drive archive")
        by_part={}
        for pid,part in src["parts"].items():
            T,V=part["nominal_torque_nm"],part["nominal_speed_rad_s"]
            if T is None or V is None:
                by_part[pid]=None
                continue
            coords=[(r["abs_nm"]/T,r["abs_rad_s"]/V) for r in rows]
            by_part[pid]=dict(witness_coordinates=coords,maximal_witness_indices=maximal(coords),
                              witness_maxima_by_coordinate=list(map(max,zip(*coords))),
                              separate_route_peak_torque_fraction=abs(peak["signed_nm"])/T,
                              separate_route_peak_speed_fraction=old["shoulder_speed_witness"]["abs_rad_s"]/V)
        cases.append(dict(**{k:old[k] for k in ("design_sha256","trace_sha256","change_m","wall_mm","payload_kg")},
                          source_joint_records_sha256=design["source_joint_records_sha256"],
                          whole_route_sample_count=metric["count"],retained_points=rows,comparisons=by_part,
                          full_trace_frontier=None))
    return dict(schema="daedalus.demo_pose_drive_witness.v1",scope=__doc__,sources={PARENT:SHA,**src["sources"]},
                demo_id=src["demo_id"],split=src["split"],knots_sha256=src["knots_sha256"],parts=src["parts"],
                coordinate_order=["abs_shoulder_torque_over_rated","abs_shoulder_speed_over_rated"],cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
