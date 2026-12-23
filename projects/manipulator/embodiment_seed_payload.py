"""Static holding demand of the same seed-derived postures with point loads at the TCP.

The base-frame tip force equals payload mass times the registered gravity vector.
Each target/load ranks the assessed seeds by ascending largest absolute joint torque;
equal values share rank. No re-solving of IK or actuator capacity assessment.
"""
import hashlib
import json
from core.assembly import gravity_vector, joint_torques
from . import embodiment_seed_gravity as parent

PARENT="embodiment-seed-gravity-v1.json"
SHA="a9b65fb89cac8510d32b066f89762bb72b62676ab2190e724ee7f67d04a24581"
MASSES=(0.,.125,.25)


def study():
    raw=(parent.prior.DATA/PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Unexpected static holding archive")
    src=json.loads(raw)
    arm=parent.prior.build_arm()
    gravity=gravity_vector()
    if (parent.prior._digest(arm.model_dump(mode="json"))!=src["design_sha256"] or
            parent.DENSITY!=src["density_kg_m3"] or gravity.tolist()!=src["gravity_base_m_s2"]):
        raise ValueError("Incompatible design, density or gravity")
    rows=[]
    for old in src["rows"]:
        hold=old["holding"]
        row={k:old[k] for k in ("ordinal","target_m","target_id","seed_id","changed_joint","sign","status","assessment","source_row_sha256")}
        row.update(q_sha256=hold["q_sha256"] if hold else None,loads=[])
        for mass in MASSES:
            result=None
            if hold is not None:
                q=hold["q_rad"]
                if parent.prior._digest(q)!=hold["q_sha256"]:
                    raise ValueError("Posture identity mismatch")
                tau=joint_torques(arm,q,parent.DENSITY,tip_force_n=mass*gravity).tolist()
                if mass==0 and tau!=hold["signed_nm"]:
                    raise ValueError("Zero-load torque mismatch")
                i=max(range(arm.dof),key=lambda j:abs(tau[j]))
                result=dict(signed_nm=tau,increment_from_zero_nm=[x-b for x,b in zip(tau,hold["signed_nm"],strict=True)],
                            peak_joint=src["joint_names"][i],peak_signed_nm=tau[i],peak_abs_nm=abs(tau[i]))
            row["loads"].append(dict(payload_kg=mass,holding=result))
        rows.append(row)
    summaries=[]
    for target in src["summaries"]:
        target_rows=[r for r in rows if r["target_id"]==target["target_id"]]
        for i,m in enumerate(MASSES):
            measured=sorted((r["loads"][i]["holding"]["peak_abs_nm"],r["seed_id"]) for r in target_rows if r["loads"][i]["holding"])
            ranking=[]
            for index,(value,seed_id) in enumerate(measured):
                if not index or value!=measured[index-1][0]:
                    rank=index+1
                ranking.append(dict(rank=rank,seed_id=seed_id,peak_abs_nm=value))
            summaries.append(dict(target_id=target["target_id"],target_m=target["target_m"],payload_kg=m,
                unassessed_count=len(target_rows)-len(ranking),ranking=ranking,
                peak_range_nm=[measured[0][0],measured[-1][0]] if measured else None))
    return dict(schema="daedalus.seed_payload.v1",scope=__doc__,sources={PARENT:SHA,**src["sources"]},
                design_sha256=src["design_sha256"],original_target_set_sha256=src["original_target_set_sha256"],
                seeds=src["seeds"],joint_names=src["joint_names"],density_kg_m3=parent.DENSITY,
                gravity_base_m_s2=gravity.tolist(),tcp_local_center_m=[0.,0.,0.],rows=rows,summaries=summaries)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
