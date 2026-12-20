"""Archive true heavy-plant states and screen structural displacement on its tracked path."""
import json
from .embodiment_fixture_section_drive import SECTION_SHA
from .embodiment_fixture_section_screen import assess,BEAM_SHA
from .embodiment_fixture_section_tracking import SECTIONS,ref,trial,CELL

ESTIMATOR_SHA="c9c213fa72622dc1302d1a7ff26c789d3029a9f888747c03705a28a526174df8"


def study():
    control=ref.frozen("embodiment-fixture-section-estimator-v1.json",ESTIMATOR_SHA)
    screen=ref.frozen("embodiment-fixture-section-screen-v1.json",SECTION_SHA)
    mesh=ref.frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    arm,task,design=ref.inputs(CELL[1],CELL[0])
    if task["task_sha256"]!=control["task_sha256"] or design["design_sha256"]!=screen["reference_design_sha256"]:
        raise ValueError("Mismatched task or reference geometry")
    states=[]
    def capture(i,sub,q,v,a,tau):
        tick=2*i+sub
        if tick!=len(states):
            raise ValueError("Noncontiguous plant samples")
        states.append(dict(tick=tick,time_s=tick/192,q_rad=q.tolist(),velocity_rad_s=v.tolist(),
                           acceleration_rad_s2=a.tolist(),applied_nm=tau.tolist()))
    dims=SECTIONS[-1]
    run=trial(dims,predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=True,plant_sample=capture)
    if run!=control["run"] or len(states)!=768:
        raise ValueError("Replay failed to reproduce frozen outcome or sample count")
    previous,=(c for c in screen["cases"] if c["width_height_wall_mm"]==list(dims))
    trace=dict(states=states,physical_payload_kg=control["physical_payload_kg"])
    now=assess(arm,dims,trace,spec["controller"]["known_payload_center_tool_m"],
               mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"],
               screen["specified_support_nm_rad"],screen["budget_m"])
    return dict(schema="daedalus.fixture_section_trace.v1",source_sha256=ESTIMATOR_SHA,prescribed_screen_sha256=SECTION_SHA,
                task_sha256=task["task_sha256"],joint_names=[j.name for j in arm.actuated_joints()],
                exact_rigid_replay=True,section_mm=dims,budget_m=screen["budget_m"],
                specified_support_nm_rad=screen["specified_support_nm_rad"],prescribed=previous,tracked=now,
                physical_payload_kg=trace["physical_payload_kg"],states=states,
                scope="192 Hz substep-start rigid states over [0,4) s. Same heavy section on both trajectories. "
                      "Equivalent-static tool displacement from bending, transverse shear and root rotation. "
                      "Compliance is postprocessed and does not alter the rigid controller or plant.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
