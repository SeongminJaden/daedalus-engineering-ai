"""A fixed three-site inspection panel evaluated from two archived commissioning releases."""
import json

from . import embodiment_lateral_commissioned_drive_transfer as prior

choice = prior.choice
source = prior.source
SITES = {"left":[.450,.158,.019],"right":[.451,.205,.021],"offset":[.458,.200,.024]}
GROUPS = {"complete_panel":tuple(SITES),"lateral_only":("left","right")}
PARENT_SHA = "95d0cf37cee2b70369c9d6e0d1585ef8b429f2efe8a730dd6772ce8da56dfc8a"
ARCHIVE = source.ARCHIVE.with_name("embodiment-commissioned-drive-panel-v1.json")


def grouped(site_rows, required):
    if not required or len(set(required)) != len(required):
        raise ValueError("Invalid required-site roster")
    rows = [site_rows.get(k) for k in required]
    passed = [r for r in rows if r and r["status"]=="eligible"]
    failed = [k for k,r in zip(required,rows) if r and r["status"]=="ineligible"]
    missing = [k for k,r in zip(required,rows) if not r or r["status"]=="unknown"]
    eligible = len(passed)==len(required)
    return dict(status="eligible" if eligible else "ineligible" if failed else "unknown",required=list(required),
                passes=len(passed),denominator=len(required),failed=failed,unassessed=missing,
                observed_statuses={k:r["task_status"] if r else None for k,r in zip(required,rows)},
                combined_mass_kg=passed[0]["combined_mass_kg"] if eligible else None,
                peak_shoulder_nm=max(r["peak_shoulder_nm"] for r in passed) if eligible else None,
                task_error_m=max(r["task_error_m"] for r in passed) if eligible else None)


def audit():
    pin = source.radial.previous.pinned
    earlier = pin(prior.ARCHIVE,PARENT_SHA)
    pins = earlier["sources"]
    def read(name):
        return pin(source.ARCHIVE.with_name(name),pins[name])
    parents = read(prior.PARENT)
    ak80 = read(choice.PARENT)
    adapted = read("embodiment-radial-lateral-adaptation-v1.json")
    train = read("embodiment-behavior-clone-train-v1.json")
    base = read(source.radial.ARCHIVE.name)["model"]
    model = adapted["adapted_model"]
    for goal in SITES.values():
        prior.verify_goal(goal,adapted,train)
        if goal==earlier["task"]["goal_m"]:
            raise ValueError("Reused transfer site")
    if len({tuple(g) for g in SITES.values()})!=len(SITES):
        raise ValueError("Duplicate target")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if (source.digest(model)!=earlier["policy_sha256"] or source.digest(base)!=model["base_sha256"]
            or props["design_sha256"]!=earlier["design_sha256"] or earlier["limits"]!=ak80["limits"]):
        raise ValueError("Incompatible policy, arm or constraints")
    parts = choice.transfer.prior.sizing.references()
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    measure = choice.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases,decisions = {},{}
    for part,episode in ((choice.AK10,parents["candidate"]),(choice.AK80,ak80)):
        state = prior.release_state(episode,parents["rows"][part]["phase_trace_sha256"])
        if state!=earlier["outcomes"][part]["start"]:
            raise ValueError("Changed commissioning branch")
        info = parts[part]
        results,summaries = {},{}
        for site,goal in SITES.items():
            outcome = prior.commission.task_after_release(True,arm,state,goal,earlier["limits"],model,base,
                                                        info["ideal_output_rotor_inertia_kg_m2"],measure)
            summaries[site] = choice.summarize(dict(episode,task=outcome),info,props["beam"]["mass_kg"],shoulder,earlier["mass_cap_kg"])
            results[site] = outcome
        cases[part] = dict(start=state,start_sha256=source.digest(state),hold_trace_sha256=episode["hold"]["trace_sha256"],
                           sites=results,site_summaries=summaries)
    for label,sites in GROUPS.items():
        rows = {part:grouped(case["site_summaries"],sites) for part,case in cases.items()}
        decisions[label] = dict(rows=rows,frontier=choice.frontier(rows))
    return dict(schema="daedalus.commissioned_drive_panel.v1",task_group="bidirectional_inspection_panel_v1",
                frame="world_coincident_with_arm_base",split="authored_evaluation",sites=SITES,task_sha256=source.digest(SITES),
                sources={prior.ARCHIVE.name:PARENT_SHA,**pins},design_sha256=earlier["design_sha256"],
                policy_sha256=earlier["policy_sha256"],limits=earlier["limits"],mass_cap_kg=earlier["mass_cap_kg"],
                payload_kg=.125,control_hz=32,plant_hz=256,deadline_from_release_s=.5,
                cases=cases,decisions=decisions,installed_hardware_selection=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
