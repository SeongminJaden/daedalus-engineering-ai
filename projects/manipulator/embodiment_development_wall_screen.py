"""Frozen-motion section comparison for the selected inspection trajectories."""
import json
import numpy as np
from core.materials import get_material
from physics.dynamics.equations import inverse_dynamics
from physics.dynamics.inertia import link_inertia
from . import embodiment_development_task_structure as prior
from .embodiment_fixture_section_screen import section_arm

SOURCE = ("embodiment-development-task-structure-v1.json",
          "d58cce6f1f0134070745a7d0dde497a33250232a744c2af7b8ab5a23da175b0f")


def assess(reference,wall,source,baseline):
    arm=section_arm(reference,(50,70,wall))
    link=arm.link("forearm")
    prop=link.genome.section_properties()
    modulus=get_material(link.genome.material_id).axial_modulus_pa()
    beam=(link.length_m,modulus*prop.i_y_m4,modulus*prop.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child==link.name)
    rows=[]
    for r,d,b in zip(source["rollout"],source["dynamics"],baseline["rows"],strict=True):
        if r["row_id"]!=b["source_row_id"] or d["source_row_id"]!=r["row_id"] or r["payload_kg"]!=0:
            raise ValueError("Unmatched prescribed motion")
        q=np.array(r["q_rad"])
        zero=np.zeros_like(q)
        row=dict(step=r["step"],source_row_id=r["row_id"],effective=None)
        for mode in ("gravity","effective"):
            if mode=="effective" and d["dynamic_torque_nm"] is None:
                continue
            v,a=(zero,zero) if mode=="gravity" else (np.array(d["qd_rad_s"]),np.array(d["qdd_rad_s2"]))
            tau=inverse_dynamics(arm,q,v,a,2700.)
            load=prior.wrench(arm,q,v,a,0.,[0.,0.,0.])
            if abs(tau[elbow]-load["projected_elbow_output_nm"])>1e-8:
                raise ValueError("Root moment balance differs")
            response=prior.beam.response(arm,beam,(q,v,a),0.,load,"effective")
            if wall==4:
                archived_tau=r["static_holding_torque_nm"] if mode=="gravity" else d["dynamic_torque_nm"]
                if not np.allclose(tau,archived_tau,rtol=0,atol=1e-9) or any(response[k]!=b[mode][k] for k in response):
                    raise ValueError("4 mm baseline changed")
            row[mode]=dict(torque_nm=tau.tolist(),torque_passes=bool(max(abs(tau))<=10.),
                           peak_stress_pa=response["peak_stress_pa"],tip_displacement_m=response["tip_displacement_m"])
        rows.append(row)
    return dict(wall_mm=wall,design_sha256=prior.model._digest(arm.model_dump(mode="json")),mass_kg=link.mass_kg(2700.),
                inertia_com_kg_m2=link_inertia(link,2700.).tolist(),rows=rows)


def study():
    read=prior.geom.task.postures.prior.load
    original=read(*SOURCE)
    inputs=read(*prior.geom.SOURCE)
    cases=[]
    for c,s in zip(original["cases"],inputs["cases"],strict=True):
        delta=c["forearm_change_m"]
        arm=prior.model._changed_forearm_length(prior.model.build_arm(),delta)
        if prior.model._digest(arm.model_dump(mode="json"))!=s["rollout"][0]["design_sha256"]:
            raise ValueError("Unexpected original forearm geometry")
        cases.append(dict(length_m=arm.link("forearm").length_m,forearm_change_m=delta,
                          source_run_id=s["rollout"][0]["run_id"],walls=[assess(arm,w,s,c["selected"]) for w in (4,3,2)]))
    result=dict(schema="daedalus.inspection_wall_screen.v1",source_sha256=SOURCE[1],motion_sha256=prior.geom.SOURCE[1],
                cases=cases,scope="Fixed unloaded joint poses and interior finite-difference velocities/accelerations, 50 x 70 mm outer envelope, 2700 kg/m3 uniform density. Recomputed inverse torque and distributed forearm/distal gravity and inertia. Clamped linear beam normal stress and free-end transverse bending. No thinner-arm control replay, retuning, structural allowable, vibration, buckling or hardware qualification.")
    return dict(result,content_sha256=prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
