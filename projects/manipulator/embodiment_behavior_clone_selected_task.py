"""Run the same frozen task after synthetic wall selection or direct matched access."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import embodiment_behavior_clone_selected_leg as selected
from . import embodiment_behavior_clone_stopped_task as comparison

fb,access=selected.fb,selected.access
SOURCE="embodiment-behavior-clone-selected-leg-v1.json"
SOURCE_SHA="9da96eef6c269102e03ea4b5829dba3d4f31c643ba726ffb91d3d2bd9797b2f4"


def run(wall):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    selection=fb.dynamics.load(selected.SOURCE,src["source_sha256"])
    extension=fb.dynamics.load(selected.previous.SOURCE,selection["source_sha256"])
    first=fb.dynamics.load(selected.extension.SOURCE,extension["source_sha256"])
    mid=fb.dynamics.load(selected.extension.prior.SOURCE,first["source_sha256"])
    label=f"{wall}mm"
    row=src["cases"][label]
    if row.get("status")=="unreached" or not row["final_verification"]["eligible"]:
        return dict(status="unreached",cycle_s=None)
    thin=comparison.thin
    if wall==2:
        control_key=comparison.previous.CONTROL_SHA
        control=fb.dynamics.load(comparison.previous.CONTROL,control_key)
        control_access=fb.dynamics.load(thin.SOURCE,control["source_sha256"])["thin"]["loaded"]
    else:
        control_key=thin.matched.CONTROL_SHA
        control=fb.dynamics.load(thin.matched.CONTROL,control_key)
        control_access=fb.dynamics.load(thin.matched.control.SOURCE,control["source_sha256"])["rows"]["matched_192"]["loaded"]
    original=access.loaded.model.source.matched.inputs()[-2]
    plant=access.tare.beam.section_arm(original,(50,70,wall))
    key=fb.bc._digest(plant.model_dump(mode="json"))
    if (key!=row["plant_sha256"] or key!=control["plant_sha256"] or row["selected_wall_mm"]!=wall or
            control["pose_sha256"]!=thin.matched.control.prior.SOURCE_SHA):
        raise ValueError("Incompatible task, design or controller")
    initial=row["last_state"]
    state=tuple(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
    end,task=thin.matched.control.run_task(state,.25,key,installed_arm=plant)
    if not np.isclose(task["trace"][0]["speed_m_s"],row["final_verification"]["terminal_speed_m_s"],atol=1e-14,rtol=0):
        raise ValueError("Discontinuous task handoff")
    ticks=dict(first_leg=mid["cases"][label]["motion"]["trace"][-1]["tick"],
               first_hold=first["cases"][label]["trace"][-1]["tick"],
               hold_extension=extension["cases"][label]["additional_ticks"],
               second_leg=row["second_leg"]["trace"][-1]["tick"],final_hold=row["final_hold"]["trace"][-1]["tick"],
               task=task["trace"][-1]["tick"])
    clock=sum(ticks.values())/48 if task["termination"]=="complete" else None
    direct_clock=sum(t["trace"][-1]["tick"] for t in (control_access["approach"],control_access["hold"],control["task"]))/48
    return dict(status=task["termination"],plant_sha256=key,controller_sha256=key,matched_control_sha256=control_key,
                pose_sha256=control["pose_sha256"],initial_state=initial,last_state=end,task=task,elapsed_ticks=ticks,
                selected= comparison.summary(task,clock),direct=comparison.summary(control["task"],direct_clock),
                task_difference=thin.matched.control.prior.difference(task,control["task"]))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_selected_task.v1",source_sha256=SOURCE_SHA,cases=cases,
        controller_hz=48,plant_hz=192,payload_kg=.25,scope="Cycle from common approach start to the last frozen "
        "task update, including the initial hold timeout and integral extension. Each direct comparator uses "
        "its own model-matched release with identical frozen reference. Synthetic sensing, selection and switch "
        "latency add zero simulated time. Rigid simulated dynamics and sampled outer-box geometry only."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
