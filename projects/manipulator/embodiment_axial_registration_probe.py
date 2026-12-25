"""A fixed AK10-release-relative target pair probing support along a base-frame axis."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_rail_wall_axis_choice as prior

axis, rail, source = prior.axis, prior.rail, prior.source
ARCHIVE = rail.ARCHIVE.with_name("embodiment-axial-registration-probe-v1.json")
OFFSETS_MM = ((0,24,0),(11,-7,5))
PINS = {
    "embodiment-behavior-clone-train-v1.json": "3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093",
    "embodiment-commissioned-drive-panel-v1.json": "a98cb7e7ebbe427cab6ef7c96940549c410df079e1a140ef98b09286a02b6461",
    "embodiment-connector-loaded-commission-v1.json": "e6fefc8134eeb6bcc4799e10e97531e064109a77b2a57fb4460a961a1a260fcd",
    "embodiment-connector-payload-v1.json": "75605d1470a21950f8f1ed32fa980be85897a58b5822feef36b7e60afc435acc",
    "embodiment-connector-robust-choice-v1.json": "6a66d3235fd9728ed8e8423c34d8fb52624589c112ed8355505ab52fac9d546f",
    "embodiment-connector-supervisor-v1.json": "d53cfcd7cac345e04e8f6bfa004ed2e5952d475693d1fbe9174a851f877d708f",
    "embodiment-dowel-axis-transfer-v1.json": "5a41177793abec70cc67200d419cc5db92f546f12d5d37bf10abad2e38a2ebb6",
    "embodiment-fixture-edge-fallback-v1.json": "3b8bf7460b71516233d297a3b790370611606dc4c80e9e264e73b5594c1997dc",
    "embodiment-lateral-commissioned-drive-choice-v1.json": "a9cdb22a6e8b926ef26cf6438367ab399d3122d788086737b7cd4c1c2d8d4ab4",
    "embodiment-lateral-commissioned-drive-transfer-v1.json": "95d0cf37cee2b70369c9d6e0d1585ef8b429f2efe8a730dd6772ce8da56dfc8a",
    "embodiment-lateral-policy-design-choice-v1.json": "6a743403681472b525cf376702590b231453ffcc1d5649a18302bc8764fdbd9f",
    "embodiment-lateral-rotor-commission-v1.json": "d5043a498e85bd917a05fb16a1092525ebdf0aef3116965ad638b6557fa74c9e",
    "embodiment-lateral-rotor-compensation-v1.json": "4867d0d6c0f7662702d8fd2e4572066c0a3f949a857de45076a1670e6db8dd14",
    "embodiment-lateral-rotor-replay-v1.json": "7379321f83f0cb3714e79d6c8f2627d9c27e94b7ab29cf44cfefd0421b4cd0f5",
    "embodiment-lateral-rotor-transfer-v1.json": "a12e073fdb0d60b8657ae9a7e35766ffe6561d1df5028b95a9fc842375236e59",
    "embodiment-lateral-shoulder-sizing-v1.json": "1b73421e96f8143177896d1b22e9b608f9a75aa36ccf1e9f3001a844411eddc2",
    "embodiment-lateral-wall-tolerance-v1.json": "5a7954ae74e6f443c7196b5482fe9ae518c12fc10511ee278096d89c16ad417c",
    "embodiment-octant-fixture-edge-v1.json": "ba18775b0bedd10b64fe5f0eac21d6f89b1cfb0fc5c1cdebcd88f1e417a1b7f7",
    "embodiment-panel-octant-adapter-v1.json": "356abffa587b097449bd7c3f3e06b9d29b46d445e7dbbe606790a3f867f74fed",
    "embodiment-radial-lateral-adaptation-v1.json": "03fd3a8d9202453a09039b66bc10c82acd9d0d819c8083756c817706e6c4ef84",
    "embodiment-radial-seam-gauge-v1.json": "8d2ada5ba8786e284ef868ec75576f7194cb1cc6cb81c09a7194608546bcbda3",
    "embodiment-rail-axis-adapter-v1.json": "a9a34f021c6a582dadfd1c6fa855ab0d41d7dea557a8a1a3d4af346a388ba8a8",
    "embodiment-rail-sequence-v1.json": "bf60ca9b3dcf40aa71d899d2dbd93fe69288eeec49207703b937a2e446e1e253",
    "embodiment-rail-start-comparison-v1.json": "052e69b41b2c64bf02ee34b3511facd07e7dc5fea66a68e6f3ea09dc7b572b40",
    "embodiment-rail-wall-axis-choice-v1.json": "f92f48579ea317e8356548e5104efe4570f35efb793f7416f4bf61379a1845df",
    "embodiment-rail-wall-codesign-v1.json": "c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d",
}


def targets(anchor):
    first, second = np.asarray(OFFSETS_MM)/1000
    entry = anchor + first
    return [entry.tolist(), (entry+second).tolist()]


def ordered(start, goals, step):
    rows = []
    for i, goal in enumerate(goals):
        outcome = step(start,goal) if start is not None else None
        rows.append(dict(deadline_s=(i+1)/2,goal_m=goal,start=start,outcome=outcome,
                         status=outcome["status"] if outcome else "blocked"))
        start = None
        if outcome and outcome["status"]=="passed":
            run = outcome["run"]
            trace = run["trace"]
            if (trace[-1]["tick"]!=16 or not all(run["checks"].values())
                    or source.digest(trace)!=run["trace_sha256"]
                    or any(trace[0][k]!=rows[-1]["start"][k] for k in rail.STATE)):
                raise ValueError("Invalid achieved-state handoff")
            start = {k:trace[-1][k] for k in rail.STATE}
    return rows


def audit():
    pin = source.radial.previous.pinned
    documents = {n:pin(ARCHIVE.with_name(n),h) for n,h in PINS.items()}
    sealed = documents[axis.ARCHIVE.name]
    for n,h in sealed["source_hashes"].items():
        if n not in documents:
            documents[n] = pin(ARCHIVE.with_name(n),h)
        elif PINS[n]!=h:
            raise ValueError("Inconsistent parent digest")
    r = documents[rail.ARCHIVE.name]
    radial = documents[source.radial.ARCHIVE.name]["model"]
    earlier = documents["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant = documents[axis.learned.ARCHIVE.name]["model"]
    model = sealed["model"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if (source.digest(model)!=sealed["model_sha256"] or source.digest(octant)!=model["source_octant_sha256"]
            or earlier["base_sha256"]!=source.digest(radial) or source.transfer.wall.properties(arm)["design_sha256"]!=sealed["design_sha256"]):
        raise ValueError("Inconsistent frozen model or design")
    anchors = {p:c["legs"][0]["start"] for p,c in r["cases"].items()}
    anchor = forward_kinematics(arm,anchors[prior.wall.PART]["q_rad"]).tool_position().tolist()
    goals = targets(anchor)
    bank = axis.edge.exclusions(list(documents.values()))
    axis.edge.reject_overlap(goals[0],anchor,bank)
    axis.edge.reject_overlap(goals[1],goals[0],bank)
    parts = rail.edge.prior.transfer.prior.sizing.references()
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases = {}
    for part,start in anchors.items():
        if source.digest(start)!=sealed["cases"][part]["start_sha256"]:
            raise ValueError("Invalid drive-specific release")
        cases[part] = {}
        executions = {}
        for policy in ("octant","axis"):
            def step(state,goal):
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,bank)
                base = axis.learned.adapter.infer(radial,earlier,tool,goal)
                original = axis.learned.infer(base,octant,tool,goal)
                decision = original
                if policy=="axis" and original["command_m"] is None:
                    decision = axis.learned.infer(original,model,tool,goal)
                    if decision["command_m"] is not None:
                        decision = dict(decision,branch="axis_augmented_linear")
                key = source.digest([state, goal, decision["command_m"]])
                if key not in executions:
                    executions[key] = rail.edge.execute(arm,state,goal,decision,measure,parts[part]["ideal_output_rotor_inertia_kg_m2"],sealed["limits"])
                return dict(executions[key],decision=decision,original=original,request=dict(tool_xyz=tool,goal_xyz=goal))
            cases[part][policy] = ordered(start,goals,step)
    return dict(schema="daedalus.axial_registration_probe.v1",family="ordered_axial_registration",
                split="targeted_support_probe",anchor_drive=prior.wall.PART,anchor_m=anchor,offsets_mm=OFFSETS_MM,
                goals_m=goals,task_sha256=source.digest(goals),cases=cases,overlap_bank_sha256=source.digest(bank),
                bank_sizes=[len(v) for v in bank],sources={**sealed["source_hashes"],**PINS},
                frame=r["frame"],payload_kg=.125,control_hz=32,plant_hz=256,limits=sealed["limits"],
                design_sha256=sealed["design_sha256"],policies_sha256=dict(axis=source.digest(model),octant=source.digest(octant)))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
