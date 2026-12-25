"""Independently authored positive-side fiducial from each drive's own commissioned release."""
import json

from . import embodiment_lateral_commissioned_drive_choice as choice

source = choice.source
commission = choice.commission
transfer = choice.transfer
GOAL = (.450, .207, .020)
TASK = dict(id="north_datum_207",frame="world_coincident_with_arm_base",goal_m=list(GOAL),
            split="authored_evaluation",ticks=16,provenance="Fixed world-frame point before either policy request")
PARENT = "embodiment-lateral-commissioned-drive-choice-v1.json"
SHA = "a9cdb22a6e8b926ef26cf6438367ab399d3122d788086737b7cd4c1c2d8d4ab4"
ARCHIVE = source.ARCHIVE.with_name("embodiment-lateral-commissioned-drive-transfer-v1.json")


def verify_goal(goal, adaptation, original):
    excluded = {tuple(s["goal_xyz"]) for e in original["episodes"] for s in e["samples"]}
    excluded.update(tuple(s["goal_xyz"]) for s in adaptation["training"]["rows"])
    excluded.update(map(tuple, adaptation["heldout_task"]["independent_sites_m"] + transfer.adapter.seam.SPEC["goals_m"]))
    excluded.add(transfer.GOAL_M)
    if tuple(goal) in excluded:
        raise ValueError("Target overlaps training or earlier lateral evaluation")


def release_state(episode, traces):
    if not episode["released"] or not episode["hold"] or not all(v is True for v in episode["hold"]["checks"].values()):
        raise ValueError("Missing qualifying commissioning release")
    for phase,expected in zip(("movement","hold"),traces[:2],strict=True):
        run = episode[phase]
        if source.digest(run["trace"])!=expected or expected!=run["trace_sha256"]:
            raise ValueError("Commissioning trace mismatch")
    return {k:episode["hold"]["trace"][-1][k] for k in commission.STATE}


def audit():
    pin = source.radial.previous.pinned
    pins = {PARENT:SHA,choice.PARENT:choice.SHA}
    parents = pin(source.ARCHIVE.with_name(PARENT),SHA)
    ak80 = pin(source.ARCHIVE.with_name(choice.PARENT),choice.SHA)
    name = "embodiment-radial-lateral-adaptation-v1.json"
    pins[name] = transfer.prior.sizing.prior.choice.PINS["radial-lateral-adaptation"]
    adapted = pin(source.ARCHIVE.with_name(name),pins[name])
    train_name = "embodiment-behavior-clone-train-v1.json"
    pins[train_name] = transfer.adapter.seam.PINS["behavior-clone-train"]
    train = pin(source.ARCHIVE.with_name(train_name),pins[train_name])
    pins[source.radial.ARCHIVE.name] = source.RADIAL_SHA
    base = pin(source.radial.ARCHIVE,source.RADIAL_SHA)["model"]
    model = adapted["adapted_model"]
    verify_goal(GOAL,adapted,train)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    properties = source.transfer.wall.properties(arm)
    if (properties["design_sha256"]!=parents["design_sha256"] or ak80["design_sha256"]!=parents["design_sha256"]
            or source.digest(model)!=parents["policy_sha256"] or parents["policy_sha256"]!=ak80["policy_sha256"]
            or source.digest(base)!=model["base_sha256"] or parents["control_source"]!={choice.PARENT:choice.SHA}
            or adapted["limits"]!=ak80["limits"]):
        raise ValueError("Unmatched plant, policy or protocol")
    parts = transfer.prior.sizing.references()
    measure = transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    j, = [i for i,k in enumerate(arm.actuated_joints()) if k.name=="j2_shoulder"]
    outcomes, rows = {}, {}
    for part, parent in ((choice.AK10,parents["candidate"]),(choice.AK80,ak80)):
        hashes = parents["rows"][part]["phase_trace_sha256"]
        state = release_state(parent,hashes)
        value = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        task = commission.task_after_release(True,arm,state,list(GOAL),ak80["limits"],model,base,value,measure)
        outcomes[part] = dict(start=state,start_sha256=source.digest(state),hold_trace_sha256=hashes[1],task=task)
        episode = dict(movement=parent["movement"],hold=parent["hold"],released=True,task=task)
        rows[part] = choice.summarize(episode,parts[part],properties["beam"]["mass_kg"],j,parents["mass_cap_kg"])
    return dict(schema="daedalus.lateral_commissioned_drive_transfer.v1",task=TASK,task_sha256=source.digest(TASK),
                sources=pins,catalogue_sha256=parents["catalogue_sha256"],policy_sha256=parents["policy_sha256"],
                design_sha256=parents["design_sha256"],control_hz=32,plant_hz=256,payload_kg=.125,
                limits=ak80["limits"],mass_cap_kg=parents["mass_cap_kg"],outcomes=outcomes,rows=rows,
                objectives=list(choice.OBJECTIVES),frontier=choice.frontier(rows),installed_hardware_selection=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
