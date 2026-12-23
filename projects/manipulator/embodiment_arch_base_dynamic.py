"""Base-height sensitivity on one previously timed long-arm arch route."""
import json
import numpy as np
from physics.dynamics.equations import mass_matrix
from . import embodiment_arch_command_wall as wall
from . import embodiment_arch_base_section_cost as cost

HEIGHTS = ("embodiment-arch-base-section-cost-v1.json",
           "bfb6ab47113d534ac1fba0ef53c46b67ad429319825c99337539b9e6f3b49c74")


def summarize(run, finish):
    log = run["commands"]
    times = [c["time_s"] for c in log]
    stop = run["failure"]["time_s"] if run["failure"] else finish
    durations = np.diff([*times, stop])
    if not len(log) or np.any(durations < 0) or sum(durations) <= 0:
        raise ValueError("Incomplete command clock")
    applied = np.array([c["applied_nm"] for c in log])
    requested = np.array([c["requested_nm"] for c in log])
    return dict(sites=run["sites"], failure=run["failure"], passes_all=run["passes_all"],
                clipped_commands=run["clipped_commands"], clipped_duration_s=float(sum(t for t,c in zip(durations,log) if c["clipped"])),
                peak_abs_requested_nm=np.max(abs(requested),axis=0).tolist(),peak_abs_applied_nm=np.max(abs(applied),axis=0).tolist(),
                time_weighted_rms_applied_nm=np.sqrt(np.average(applied**2,axis=0,weights=durations)).tolist(),commands=log)


def study():
    previous = wall.previous
    load, bc = previous.family.base.retime.policy.segments.load, previous.family.bc
    parent = load(*wall.SOURCE)
    source = load(*previous.lineage.SOURCE)
    heights = load(*HEIGHTS)
    variant = "both"
    base = parent["variants"][variant]
    group, = [g for g in source["groups"] if g["source_record_id"] == parent["source_record_id"]]
    targets = group["variants"][variant]
    rows = targets["rows"]
    original = bc._changed_forearm_length(bc.build_arm(),.02)
    changed = original.model_copy(deep=True)
    changed.link("base_column").genome.section.outer_height_m = heights["cases"][1]["height_mm"]/1000
    if (parent["design_sha256"] != bc._digest(original.model_dump(mode="json")) or
            parent["contract_sha256"] != bc._digest(previous.adapter.contract()) or
            parent["source_task_id"] != group["source_task_id"] or targets["target_sha256"] != base["targets_sha256"]):
        raise ValueError("Frozen motion, design or checkpoint identity differs")
    wall.verify_pair(original,changed,rows,base)
    q0 = rows[0]["retained_q_rad"]
    if q0 != base["initial_q_rad"] or base["initial_qd_rad_s"] != [0.]*6:
        raise ValueError("Initial state differs")
    delta_mass = mass_matrix(changed,q0,2700.) - mass_matrix(original,q0,2700.)
    if delta_mass[0,0] <= 0 or np.count_nonzero(delta_mass) != 1:
        raise ValueError("Could not isolate the increased base yaw inertia")
    dt = base["segment_s"]
    nominal = base["run"]
    run = previous.dynamics.simulate(changed,dict(rows=rows),dt,0.)
    old_clock = [c["time_s"] for c in nominal["commands"]]
    new_clock = [c["time_s"] for c in run["commands"]]
    if old_clock[:len(new_clock)] != new_clock or (not run["failure"] and old_clock != new_clock):
        raise ValueError("Controller clock differs")
    if [s["time_s"] for s in run["sites"]] != [s["time_s"] for s in nominal["sites"]]:
        raise ValueError("Waypoint deadlines differ")
    finish = nominal["sites"][-1]["time_s"]
    return dict(schema="daedalus.arch_base_dynamic.v1",sources=dict([wall.SOURCE,previous.lineage.SOURCE,HEIGHTS]),
                lineage={k:parent[k] for k in ("source_task_id","source_record_id","origin_m","split","checkpoint_sha256",
                    "checkpoint_file_sha256","contract_sha256","weights_sha256","ik_seed_sha256","protocol")},
                variant=variant, source_rows_sha256=base["source_rows_sha256"],targets_sha256=base["targets_sha256"],
                calls_sha256=bc._digest(base["calls"]),segment_s=dt,initial_q_rad=q0,initial_qd_rad_s=base["initial_qd_rad_s"],
                joint_names=[j.name for j in original.actuated_joints()],density_kg_m3=2700.,extra_yaw_inertia_kg_m2=float(delta_mass[0,0]),
                runs=[dict(height_mm=arm.link("base_column").genome.section.outer_height_m*1000,
                           design_sha256=bc._digest(arm.model_dump(mode="json")),**summarize(outcome,finish))
                      for arm,outcome in ((original,nominal),(changed,run))],
                scope="One previously timed edited long-arm arch route. Geometry matched in plant and inverse dynamics "
                      "controller, while the frozen policy calls, references, gains, integration and load are fixed. "
                      "Independent of the untimed extended-TCP correction paths. Torque commands are model outputs; "
                      "motor ratings, thermal limits, contact and hardware tracking are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
