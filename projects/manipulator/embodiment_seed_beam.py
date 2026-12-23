"""Static forearm root stress and transverse forearm-tip deflection by IK seed and load.

The existing uniform clamped beam carries forearm self-weight, downstream link weights
and a TCP-origin point mass under base-frame gravity. Four signed axial/biaxial root
corner stresses are evaluated. The displacement is local to the forearm free end.
No compliance at the elbow, tip orientation feedback, vibration or allowable is modeled.
"""
import json
import numpy as np
from core.assembly import gravity_vector
from . import embodiment_seed_payload as seed
from . import embodiment_demo_pose_beam as beam

SOURCE="embodiment-seed-payload-v1.json"
SHA="9f51a5fe97bbe22ddef30fe7a8487ddb7e495a0b1a9dd80b641e21343a485015"
METRICS=("peak_stress_pa","tip_displacement_m")


def study():
    src=beam.payload.load(SOURCE,SHA)
    gravity=beam.payload.load(seed.PARENT,seed.SHA)
    arm=seed.parent.prior.build_arm()
    digest=seed.parent.prior._digest
    if (src["sources"][seed.PARENT]!=seed.SHA or not digest(arm.model_dump(mode="json"))==src["design_sha256"]==gravity["design_sha256"]
            or src["density_kg_m3"]!=beam.payload.base.DENSITY or src["gravity_base_m_s2"]!=gravity_vector().tolist()
            or src["tcp_local_center_m"]!=list(beam.payload.TCP)):
        raise ValueError("Incompatible geometry, load or gravity model")
    section=beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    rows=[]
    for load_row,pose in zip(src["rows"],gravity["rows"],strict=True):
        keys=("target_id","target_m","seed_id","source_row_sha256","status","assessment")
        if any(pose[k]!=load_row[k] for k in keys):
            raise ValueError("Incompatible load and posture sources")
        row={k:load_row[k] for k in (*keys,"ordinal","sign","changed_joint","q_sha256")}
        row.update(load_row_sha256=digest(load_row),loads=[])
        rows.append(row)
        for mass,load in zip(seed.MASSES,load_row["loads"],strict=True):
            if mass!=load["payload_kg"]:
                raise ValueError("Incompatible payload roster")
            result=None
            if pose["status"]=="reached":
                q=np.asarray(pose["holding"]["q_rad"])
                if digest(q.tolist())!=row["q_sha256"] or load["holding"] is None:
                    raise ValueError("Invalid reached state")
                z=np.zeros_like(q)
                result=beam.response(arm,section,(q,z,z),mass,load["holding"]["signed_nm"],elbow)
            elif pose["holding"] is not None or load["holding"] is not None:
                raise ValueError("Refused state contains load result")
            row["loads"].append(dict(payload_kg=mass,beam=result))
    summaries=[]
    for target in gravity["summaries"]:
        for i,m in enumerate(seed.MASSES):
            cohort=[r for r in rows if r["target_id"]==target["target_id"]]
            reached=[r for r in cohort if r["loads"][i]["beam"] is not None]
            extrema={}
            for k in METRICS:
                ordered=sorted((r["loads"][i]["beam"][k],r["seed_id"]) for r in reached)
                extrema[k]=[dict(value=v,seed_id=s) for v,s in (ordered[0],ordered[-1])] if ordered else None
            summaries.append(dict(target_id=target["target_id"],target_m=target["target_m"],payload_kg=m,
                                  assessed=len(reached),unassessed=len(cohort)-len(reached),extrema=extrema))
    return dict(schema="daedalus.seed_beam.v1",scope=__doc__,sources={SOURCE:SHA,**src["sources"]},
                design_sha256=src["design_sha256"],original_target_set_sha256=src["original_target_set_sha256"],
                section=section,density_kg_m3=src["density_kg_m3"],tcp_local_center_m=src["tcp_local_center_m"],
                gravity_base_m_s2=src["gravity_base_m_s2"],seeds=src["seeds"],rows=rows,summaries=summaries)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
