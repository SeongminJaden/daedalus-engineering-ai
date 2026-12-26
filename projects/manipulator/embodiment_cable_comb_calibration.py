"""Train a bounded translation adapter on a separate calibration cube; evaluate two cable-comb marks."""
import itertools
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_inspection_rack_transfer as rack

io, source, sim, dev = rack.io, rack.source, rack.sim, rack.dev
RACK = ("embodiment-inspection-rack-transfer-v1.json",
        "953a2f5fb9e908c3e14db5c25ddfc3a3ed3fc7807f06f8410d0ccfa5b2fa1f4f")
TRAIN = dict(family="centred_100mm_calibration_volume", split="synthetic_train", origin_mm=[300,100,110],
             half_width_mm=50, label="registered ideal Cartesian translation controller")
FIXTURE = dict(family="cable_comb_locator", frame="robot_base", origin_mm=[424,211,65],
               vertical_pitch_mm=13, mode="two independent marks from verified release")


def train(parent_sha):
    teacher = sim.source.radial.bc.teacher()
    origin = np.asarray(TRAIN["origin_mm"])/1000
    rows = []
    for corner in itertools.product((-TRAIN["half_width_mm"],TRAIN["half_width_mm"]),repeat=3):
        delta = np.asarray(corner)/1000
        rows.append(dict(tool_m=origin.tolist(),goal_m=(origin+delta).tolist(),delta_m=delta.tolist(),
                         label_m=(teacher["gain"]*delta).tolist()))
    x,y = (np.asarray([r[k] for r in rows]) for k in ("delta_m","label_m"))
    matrix,_,rank,_ = np.linalg.lstsq(x,y,rcond=None)
    if rank != 3 or not np.allclose(x@matrix,y,atol=1e-12,rtol=0):
        raise ValueError("Calibration training labels incompatible")
    body = dict(schema="daedalus.centred_cube_translation.v1",protocol=TRAIN,teacher_sha256=teacher["content_sha256"],
                parent_sha256=parent_sha,training_sha256=io.digest(rows),matrix=matrix.tolist(),
                lower_m=x.min(axis=0).tolist(),upper_m=x.max(axis=0).tolist())
    return dict(body=body,sha256=io.digest(body)),rows


def query(model, parent, tool, goal):
    if io.digest(model["body"]) != model["sha256"]:
        raise ValueError("Corrupted frozen calibration model")
    if parent["command_m"] is not None or parent["status"] != "abstained":
        return parent
    delta = np.subtract(goal,tool)
    body = model["body"]
    margin = float(max(np.max(delta-body["upper_m"]),np.max(body["lower_m"]-delta)))
    issued = margin <= 1e-12
    return dict(status="issued" if issued else "abstained",branch="calibration_cube" if issued else None,
                margin_m=margin,command_m=(tool+delta@body["matrix"]).tolist() if issued else None)


def audit():
    old_adapter = io.pinned(dev.replay.ADAPTER)["model"]
    model,new_rows = train(old_adapter["sha256"])
    goals = [[v/1000 for v in FIXTURE["origin_mm"]], [FIXTURE["origin_mm"][0]/1000,FIXTURE["origin_mm"][1]/1000,
              (FIXTURE["origin_mm"][2]+FIXTURE["vertical_pitch_mm"])/1000]]
    seal = io.digest([FIXTURE,goals,model["sha256"],source.NOMINAL,.020,.004,16])
    old = io.pinned(RACK)
    donor = io.pinned(source.NOMINAL)
    axial = io.pinned(source.base.ADAPTER)["model"]
    dowel = io.pinned(dev.replay.policy.DOWEL)
    cartridge = io.pinned(rack.ferrule.previous.transfer.CHOICE)
    terminal = io.pinned(rack.ferrule.previous.FIRST)
    sequence = io.pinned(rack.ferrule.SEQUENCE)
    ferrule = io.pinned(rack.FERRULE)
    aspect = io.pinned(dev.ASPECT)
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(source.base.adapter.EVALUATION))
    history = donor["legs"]+[r["outcome"] for r in dowel["trials"]]+aspect["legs"]
    history.extend(r for c in terminal["cases"].values() for r in c["trials"])
    history.extend(c["second"] for c in sequence["cases"].values())
    history.extend(r for c in ferrule["cases"].values() for r in c["legs"])
    known = [dict(goal_m=r["goal_m"],tool_m=r.get("tool_m")) for r in history]
    known.extend(dict(goal_m=g,tool_m=c["achieved_tool_m"]) for c in terminal["cases"].values() for g in cartridge["goals_m"])
    bank = rack.ferrule.append_history(bank,known)
    if io.digest(bank) != old["bank_sha256"]:
        raise ValueError("Different historical exclusions")
    bank = rack.ferrule.append_history(bank,[dict(goal_m=r["policy"]["goal_m"],tool_m=r["policy"].get("tool_m"))
                                            for c in old["cases"].values() for r in c["legs"]])
    state = donor["release"]
    name = old["protocol"]["choice"]
    ident = old["cases"][name]["identity"]
    if (io.digest(state) != old["protocol"]["releases"][name] or ident != donor["identity"] or
            old_adapter["sha256"] != old["protocol"]["model_sha256"] or io.digest(old_adapter["body"]) != old_adapter["sha256"] or
            old_adapter["body"]["parent_sha256"] != axial["sha256"] or io.digest(trained["model"]) != axial["body"]["parent_sha256"]
            or donor["payload_kg"] != source.parent.commissioning.loaded.MASS or donor["rates_hz"] != [32,256]):
        raise ValueError("Different design, release, policy or plant conditions")
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm) != donor["properties"]:
        raise ValueError("Different design geometry")
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    all_train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+old_adapter["body"]["added"]+new_rows
    goal_spacing = rack.separation(goals,bank,all_train)
    measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    runs,trials = {},[]
    for goal in goals:
        delta = np.subtract(goal,tool)
        spacing = min(math.dist(delta,r["delta_m"]) for r in all_train)
        status = "eligible" if all(r["eligible"] for r in goal_spacing) else "excluded_fixture"
        if status == "eligible":
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
            except ValueError:
                status = "excluded_history"
            if spacing < dev.replay.policy.SPACING:
                status = "excluded_training"
        modes = {}
        if status == "eligible":
            old_dec = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            octant = sim.axis.learned.infer(old_dec,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
            axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
            if axis is not octant and axis["command_m"] is not None:
                axis = dict(axis,branch="axis_augmented_linear")
            parent = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,dev.replay.policy.SPACING)
            baseline = dev.replay.policy.extend(old_adapter,parent,tool,goal)
            actions = (baseline,query(model,baseline,tool,goal))
        else:
            actions = (None,None)
        for mode,action in zip(("baseline","adapted"),actions,strict=True):
            key = None
            outcome = action["status"] if action else status
            if action and action["command_m"] is not None:
                key = io.digest([seal,ident,state,goal,action["command_m"],donor["limits"],donor["caps"]])
                if key not in runs:
                    execution = sim.rail.edge.execute(arm,state,goal,action,measure,ident["inertia_kg_m2"],donor["limits"])
                    verdict = source.base.disposition(execution["run"],state,ident,donor["caps"])
                    runs[key] = dict(**execution,result=verdict)
                result = runs[key]
                outcome = result["result"]["status"] if result["run"] else result["status"]
            modes[mode] = dict(decision=action,status=outcome,execution_key=key)
        trials.append(dict(goal_m=goal,training_delta_gap_m=spacing,modes=modes))
    return dict(schema="daedalus.cable_comb_calibration.v1",sources=dict([RACK,source.NOMINAL,dev.replay.ADAPTER]),fixture=FIXTURE,
                evaluation_sha256=seal,model=model,training_rows=new_rows,identity=ident,release=state,tool_m=tool,
                caps=donor["caps"],limits=donor["limits"],rates_hz=donor["rates_hz"],payload_kg=donor["payload_kg"],ticks=16,
                historical_bank_sha256=io.digest(bank),goal_spacing=goal_spacing,trials=trials,executions=runs,
                scope="New authored synthetic fixture; two independent trials. Cube teacher labels used only during fitting.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
