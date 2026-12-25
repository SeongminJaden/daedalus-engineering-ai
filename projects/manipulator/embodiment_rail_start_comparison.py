"""Compare exit-mark inspection from release versus a successful preceding rail leg."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail

source = rail.source
edge = rail.edge
choice = rail.parent.panel.choice
SHA = "bf60ca9b3dcf40aa71d899d2dbd93fe69288eeec49207703b937a2e446e1e253"
ARCHIVE = source.ARCHIVE.with_name("embodiment-rail-start-comparison-v1.json")


def screen(entry,exit_task,mass,cap,shoulder,require_policy_exit):
    tasks = (entry,exit_task)
    fail,unknown = [],[]
    for site,task in zip(("entry","exit"),tasks):
        if task is None:
            unknown.append(site)
        elif task["status"]!="passed":
            fail.append([site,task["status"]])
        elif not task["run"] or not all(v is True for v in task["run"]["checks"].values()):
            raise ValueError("Passed status lacks passing gates")
    if cap is None:
        unknown.append("mass_cap")
    elif not math.isfinite(cap) or cap < 0:
        raise ValueError("Invalid mass cap")
    elif mass>cap:
        fail.append(["mass","over_cap"])
    if require_policy_exit and exit_task:
        branch = (exit_task.get("decision") or {}).get("branch")
        if branch == "deterministic_teacher_fallback":
            fail.append(["exit","teacher_required"])
        elif branch not in ("frozen_radial","octant_linear"):
            unknown.append("exit_policy_provenance")
    cmds = [t["command"] for outcome in tasks if outcome and outcome["run"] for t in outcome["run"]["trace"] if t["command"]]
    return dict(status="ineligible" if fail else "unknown" if unknown else "eligible",failed=fail,missing=unknown,
                combined_mass_kg=mass,peak_shoulder_nm=max(abs(c["requested_nm"][shoulder]) for c in cmds) if cmds else None,
                task_error_m=max(t["run"]["terminal_error_m"] for t in tasks) if all(t and t["run"] and t["run"]["checks"]["completed"] for t in tasks) else None)


def audit():
    pin = source.radial.previous.pinned
    seq = pin(rail.ARCHIVE,SHA)
    def read(name):
        return pin(rail.ARCHIVE.with_name(name),seq["sources"][name])
    commission = read(rail.parent.ARCHIVE.name)
    budgets = read(edge.prior.PARENT)
    frozen = read("embodiment-radial-lateral-adaptation-v1.json")["adapted_model"]
    base = read(source.radial.ARCHIVE.name)["model"]
    model = read(edge.learned.ARCHIVE.name)["model"]
    teacher = source.radial.bc.teacher()
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if (source.digest(rail.SITES)!=seq["task_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=seq["design_sha256"]
            or source.digest(model)!=seq["policy_sha256"] or source.digest(frozen)!=commission["baseline_sha256"]
            or teacher["content_sha256"]!=seq["teacher_sha256"] or source.digest(base)!=frozen["base_sha256"]
            or seq["payload_kg"]!=.125 or seq["limits"]!=commission["limits"]):
        raise ValueError("Mismatched plant, supervisor, protocol or targets")
    parts = edge.prior.transfer.prior.sizing.references()
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    cases,decisions = {},{}
    for part in (choice.AK10,choice.AK80):
        state = commission["cases"][part]["start"]
        entry,exit_leg = seq["cases"][part]["legs"]
        if (source.digest(state)!=seq["cases"][part]["start_sha256"] or entry["start"]!=state or
                entry["status"]!="passed" or any(entry["outcome"]["run"]["trace"][-1][k]!=exit_leg["start"][k] for k in rail.STATE)):
            raise ValueError("Unmatched sequential control")
        goal = rail.SITES[1][1]
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        req = dict(tool_xyz=tool,goal_xyz=goal)
        baseline = edge.learned.adapter.infer(base,frozen,tool,goal)
        octant = edge.learned.infer(baseline,model,tool,goal)
        outcomes = rail.parent.dispatch(req,baseline,octant,teacher,
                    lambda d:edge.execute(arm,state,goal,d,measure,parts[part]["ideal_output_rotor_inertia_kg_m2"],seq["limits"]))
        independent = outcomes["supervisor"]
        cases[part] = dict(release_sha256=source.digest(state),entry_trace_sha256=entry["outcome"]["run"]["trace_sha256"],
                           independent_request=req,independent_exit=independent,sequential_exit=dict(
                               request=exit_leg["outcome"]["request"],state_sha256=source.digest(exit_leg["start"]),
                               decision=exit_leg["outcome"]["decision"],status=exit_leg["status"],
                               metrics={k:v for k,v in exit_leg["outcome"]["run"].items() if k not in ("trace","beam")}))
        for protocol,outcome in (("ordered",exit_leg["outcome"]),("independent",independent)):
            for requirement in ("supervised","learned_exit_required"):
                key = protocol+"_"+requirement
                row = screen(entry["outcome"],outcome,budgets["rows"][part]["combined_mass_kg"],commission["mass_cap_kg"],
                             shoulder,requirement=="learned_exit_required")
                decisions.setdefault(key,dict(rows={} ))["rows"][part] = row
    for d in decisions.values():
        d["frontier"] = choice.frontier(d["rows"])
    return dict(schema="daedalus.rail_start_comparison.v1",sources={rail.ARCHIVE.name:SHA,**seq["sources"]},
                evaluation_use="reused_development",task_sha256=seq["task_sha256"],design_sha256=seq["design_sha256"],
                policy_sha256=seq["policy_sha256"],teacher_sha256=seq["teacher_sha256"],goals=rail.SITES,
                payload_kg=.125,deadline_per_leg_s=.5,ordered_total_s=1.,independent_return_s=None,
                limits=seq["limits"],mass_cap_kg=commission["mass_cap_kg"],cases=cases,decisions=decisions)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
