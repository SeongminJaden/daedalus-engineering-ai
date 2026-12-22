"""Fixed inspection motion with zero and 250 g point loads at the tool origin."""
import json
import numpy as np
from core.materials import get_material
from . import embodiment_development_strength_basis as basis
from .embodiment_forward import point_terms

prior=basis.replay.screen.prior


def evaluate(case):
    arm=prior.model._changed_forearm_length(prior.model.build_arm(),case["forearm_change_m"])
    link=arm.link("forearm")
    if prior.model._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or link.genome.section.wall_thickness_m!=.004:
        raise ValueError("Design mismatch")
    sec=link.genome.section_properties()
    e=get_material(link.genome.material_id).axial_modulus_pa()
    beam=(link.length_m,e*sec.i_y_m4,e*sec.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    samples=[]
    for r,d,b in zip(case["rollout"],case["dynamics"],case["matched_structure"],strict=True):
        if r["row_id"]!=d["source_row_id"] or not b["matched"] or r["payload_kg"]!=0 or r["step"]!=b["step"]:
            raise ValueError("Unmatched unloaded motion")
        q=np.array(r["q_rad"])
        row=dict(step=r["step"],source_row_id=r["row_id"],effective=None)
        for mode in ("gravity","effective"):
            if mode=="effective" and d["dynamic_passes"] is None:
                continue
            v,a=(np.zeros_like(q),np.zeros_like(q)) if mode=="gravity" else (np.array(d["qd_rad_s"]),np.array(d["qdd_rad_s2"]))
            base=np.array(r["static_holding_torque_nm"] if mode=="gravity" else d["dynamic_torque_nm"])
            pair=[]
            for mass in (0.,.25):
                m,g,c=point_terms(arm,q,v,mass,[0.,0.,0.])
                tau=base+m@a+g+c
                load=prior.wrench(arm,q,v,a,mass,[0.,0.,0.])
                if abs(tau[elbow]-load["projected_elbow_output_nm"])>1e-8:
                    raise ValueError("Independent elbow projection mismatch")
                result=prior.beam.response(arm,beam,(q,v,a),mass,load,"effective")
                ref=b["wall_screen_row"][mode]
                if mass==0 and (not np.allclose(tau,ref["torque_nm"],atol=1e-9,rtol=0) or any(result[k]!=ref[k] for k in ("peak_stress_pa","tip_displacement_m"))):
                    raise ValueError("Unloaded baseline mismatch")
                pair.append(dict(payload_kg=mass,torque_nm=tau.tolist(),peak_torque_nm=float(max(abs(tau))),
                                 peak_stress_pa=result["peak_stress_pa"],tip_displacement_m=result["tip_displacement_m"]))
            row[mode]=pair
        samples.append(row)
    peaks={}
    for metric in ("peak_torque_nm","peak_stress_pa","tip_displacement_m"):
        values=[max(r["effective"][i][metric] for r in samples if r["effective"]) for i in (0,1)]
        peaks[metric]=dict(unloaded=values[0],loaded=values[1],difference=values[1]-values[0])
    return dict(design_sha256=case["design_sha256"],forearm_change_m=case["forearm_change_m"],rows=samples,interior_peaks=peaks)


def study():
    source=prior.geom.task.postures.prior.load(*basis.SOURCE)
    result=dict(schema="daedalus.inspection_payload_screen.v1",source_sha256=basis.SOURCE[1],tool_local_com_m=[0.,0.,0.],
                cases=[evaluate(c) for c in source["cases"] if c["wall_mm"]==4],
                scope="Prescribed unloaded trajectory held fixed. Point payload gravity, translational inertia and velocity bias; no payload rotational inertia, tracking replay, feedback deformation or design allowables.")
    return dict(result,content_sha256=prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
