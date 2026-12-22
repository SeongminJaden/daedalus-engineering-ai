"""Gravity and instantaneous beam response on selected and control inspection postures."""
import json
import numpy as np
from core.materials import get_material
from . import embodiment_development_task_geometry as geom
from . import embodiment_behavior_clone_detour_response as beam
from .embodiment_fixture_wrench import wrench

SOURCE = ("embodiment-development-task-geometry-v1.json",
          "c22a78be8c79349229c94a35423f3b94912d84f94fc6a67d6dcd15679e8fe77d")
model = geom.task.model


def assess(arm, source, geometry):
    link = arm.link("forearm")
    section = link.genome.section_properties()
    modulus = get_material(link.genome.material_id).axial_modulus_pa()
    rigidities = (link.length_m,modulus*section.i_y_m4,modulus*section.i_x_m4)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child==link.name)
    rows = []
    for tick,dyn,g in zip(source["rollout"],source["dynamics"],geometry["samples"],strict=True):
        if (tick["row_id"]!=g["source_row_id"] or dyn["source_row_id"]!=tick["row_id"]
                or tick["design_sha256"]!=model._digest(arm.model_dump(mode="json")) or tick["payload_kg"]!=0
                or tick["assumed_density_kg_m3"]!=2700.):
            raise ValueError("Unmatched structural load case")
        q = np.array(tick["q_rad"])
        zero = np.zeros_like(q)
        row=dict(step=tick["step"],source_row_id=tick["row_id"],dynamics_row_id=dyn["row_id"],
                 position_error_m=tick["goal_error_m"],geometry_passes=g["primary_passes"],effective=None)
        modes=[("gravity",zero,zero,tick["static_holding_torque_nm"])]
        if dyn["status"]=="interior_estimate":
            modes.append(("effective",np.array(dyn["qd_rad_s"]),np.array(dyn["qdd_rad_s2"]),dyn["dynamic_torque_nm"]))
        for mode,v,a,torque in modes:
            load=wrench(arm,q,v,a,0.,[0.,0.,0.])
            error=abs(torque[elbow]-load["projected_elbow_output_nm"])
            if error>1e-8:
                raise ValueError("Elbow moment projection differs from archived dynamics")
            row[mode]=dict(root_force_n=load["effective_force_n"],root_moment_nm=load["effective_moment_nm"],
                           projection_error_nm=error,**beam.response(arm,rigidities,(q,v,a),0.,load,"effective"))
        rows.append(row)
    return dict(rows=rows,section=link.genome.section.model_dump(mode="json"),length_m=link.length_m,
                material_id=link.genome.material_id,modulus_pa=modulus,
                task_position_passes=all(r["position_error_m"]<=.005 for r in rows),
                geometry_passing_samples=sum(r["geometry_passes"] for r in rows))


def study():
    load=geom.task.postures.prior.load
    geometry=load(*SOURCE)
    selected=load(*geom.SOURCE)
    original=load(*geom.task.postures.prior.SOURCE)
    cases=[]
    for g,s,o in zip(geometry["cases"],selected["cases"],original["cases"],strict=True):
        delta=g["forearm_change_m"]
        arm=model._changed_forearm_length(model.build_arm(),delta)
        cases.append(dict(forearm_change_m=delta,selected=assess(arm,s,g["selected"]),original=assess(arm,o,g["original"])))
    archive=dict(schema="daedalus.inspection_task_structure.v1",source_sha256=SOURCE[1],
        selected_sha256=geom.SOURCE[1],original_sha256=geom.task.postures.prior.SOURCE[1],cases=cases,
        scope="Uniform clamped hollow forearm under self and downstream link gravity, plus distributed rigid translational and rotary inertia at interior finite-difference states. Unloaded tool. Signed axial and biaxial root corner stress; forearm free-end transverse bending. Independent instantaneous equilibria, no structural allowable, vibration, hardware, tool displacement or deformation feedback.")
    return dict(archive,content_sha256=model._digest(archive))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
