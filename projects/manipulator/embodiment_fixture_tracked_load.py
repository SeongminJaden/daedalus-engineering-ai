"""Estimate forearm deformation from a selected rigid trajectory's actual state and held input."""
import json
import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_load import ROOT, load_spec
from .embodiment_fixture_refit_blend import development_trial
from .embodiment_fixture_selection_audit import MATRIX_SHA
from .embodiment_fixture_stress import corners
from .embodiment_fixture_tcp import propagate
from .embodiment_fixture_wrench import TOL_NM, frozen, frozen_arms

CELL=("panel_rows-02","candidate",0.)


def structural(arm,beam,elbow,q,v,a,tau,payload,com):
    section=arm.link("forearm")
    row=loads(arm,q,v,a,payload,com)
    fk=forward_kinematics(arm,q)
    frame=fk.link_transforms["forearm"]
    moment=np.asarray(row["total_root_moment_nm"])
    force=np.asarray(row["total_root_force_n"])
    axis=fk.joint_axes[arm.actuated_joints()[elbow].name]
    residual=abs(-float(axis@frame[:3,:3]@moment)-tau[elbow])
    if not residual<=TOL_NM:
        raise ValueError("Forearm root wrench differs from applied elbow torque")
    stress=corners(section,force,moment)
    corner=max(stress,key=lambda c:abs(stress[c]))
    rot,bend=tip_response(*beam,row)
    end=frame.copy()
    end[:3,3]+=end[:3,0]*section.length_m
    tcp=propagate(end,fk.tool,bend,rot)
    return dict(signed_root_normal_pa=stress[corner],corner_yz_sign=corner,
                tool_bend_base_m=tcp["linear_tool_displacement_base_m"],tool_bend_m=tcp["linear_tool_displacement_m"],
                elbow_projection_residual_nm=float(residual))


def study():
    matrix=frozen("embodiment-fixture-blend-matrix-v1.json",MATRIX_SHA)
    control,=(c["blended"] for c in matrix["cases"] if (c["task_id"],c["role"],c["velocity_phase"])==CELL)
    return capture(CELL, "blended", MATRIX_SHA, control, development_trial)


def capture(cell, protocol, source_sha, control, trial):
    task,role,phase=cell
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    choice,arm=next((c,a) for r,c,a in frozen_arms() if r==role)
    definition,=(t for t in spec["tasks"] if t["task_id"]==task and t["split"]=="development")
    if (choice["design_sha256"],definition["task_sha256"])!=(control["design_sha256"],control["task_sha256"]):
        raise ValueError("Selected arm or task digest differs")
    section=arm.link("forearm")
    props=section.genome.section_properties()
    modulus=get_material(section.genome.material_id).axial_modulus_pa()
    beam=(section.length_m,modulus*props.i_y_m4,modulus*props.i_x_m4)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    trace=[]
    peaks={"transfer":{},"hold":{}}
    def observe(update,sub,q,v,a,tau):
        tick=2*update+sub
        if tick!=len(trace):
            raise ValueError("Non-contiguous plant samples")
        result=structural(arm,beam,elbow,q,v,a,tau,spec["evaluator_only"]["physical_payload_kg"],
                          spec["controller"]["known_payload_center_tool_m"])
        sample=dict(tick=tick,time_s=tick/192,q_rad=q.tolist(),velocity_rad_s=v.tolist(),
                    acceleration_rad_s2=a.tolist(),applied_nm=tau.tolist(),**result)
        trace.append(sample)
        phase_peaks=peaks["transfer" if update<192 else "hold"]
        for metric,value in (("absolute_root_normal_pa",abs(result["signed_root_normal_pa"])),("tool_bend_m",result["tool_bend_m"])):
            if metric not in phase_peaks or value>phase_peaks[metric]["value"]:
                phase_peaks[metric]=dict(value=value,tick=tick,time_s=tick/192)
    replay=trial(cell,plant_sample=observe)
    if replay!=control or len(trace)!=768:
        raise ValueError("Tracked replay differs from frozen selected outcome")
    return dict(schema="daedalus.fixture_tracked_load.v1",split="development",task_id=task,role=role,
                velocity_phase=phase,protocol=protocol,matrix_sha256=source_sha,design_sha256=control["design_sha256"],
                task_sha256=control["task_sha256"],joint_names=[j.name for j in arm.actuated_joints()],
                archive_replay_exact=True,physical_payload_kg=spec["evaluator_only"]["physical_payload_kg"],
                peak_by_period=peaks,max_elbow_projection_residual_nm=max(r["elbow_projection_residual_nm"] for r in trace),
                states=trace,scope="True simulated rigid state and held applied torque at each 192 Hz plant substep "
                "start, [0,2) transfer and [2,4) hold. Equivalent static signed axial and biaxial bending root "
                "stress and linearized tool-origin motion from forearm bending only. No elastic vibration, "
                "joint compliance, measurement or structural allowable provided.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
