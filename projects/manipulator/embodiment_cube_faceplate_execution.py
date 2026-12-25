"""Evaluate the sealed Cartesian cube extension on reused faceplate and fresh tooling-ball centers."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cube_datum_adapter as cube

prior, source, axis, rail = cube.prior, cube.source, cube.axis, cube.rail
ARCHIVE = cube.ARCHIVE.with_name("embodiment-cube-faceplate-execution-v1.json")
SHA = "723f148c0416b0221ce3c7ea4c5423128bbeb717e1aa0eb312b287beb799bca4"
FRESH = ([.451,.173,.024],[.458,.182,.020])


def audit():
    pin = source.radial.previous.pinned
    trained = pin(cube.ARCHIVE,SHA)
    face = pin(prior.ARCHIVE,trained["faceplate_source_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    model, rows = trained["model"], trained["train_rows"]
    base = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    axis_model = docs[axis.ARCHIVE.name]["model"]
    if (source.digest(model)!=trained["model_sha256"] or source.digest(rows)!=model["training_sha256"] or
            source.digest(axis_model)!=model["parent_sha256"] or face["policy_sha256"]!=model["parent_sha256"]):
        raise ValueError("Inconsistent policy lineage")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"]!=face["design_sha256"]:
        raise ValueError("Commissioned arm mismatch")
    known = [{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if axis.edge.coordinates(g)]
    development = axis.edge.exclusions([*docs.values(),known])
    fresh_bank = axis.edge.exclusions([face,trained,*docs.values(),known])
    for g in FRESH:
        if any(np.allclose(g,known,atol=1e-12,rtol=0) for known in fresh_bank[0]):
            raise ValueError("Repeated evaluation goal")
        cube.separation(rows,g)
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    tasks = {}
    for name,split,goals,bank in (("faceplate","reused_development",prior.GOALS,development),
                                   ("tooling_balls","predeclared_evaluation",FRESH,fresh_bank)):
        cases = {}
        for part,c in face["cases"].items():
            start = c["legs"][0]["start"]
            if source.digest(start)!=c["start_sha256"] or c["start_sha256"]!=trained["cases"][part]["start_sha256"]:
                raise ValueError("Release changed")
            runs = {}
            modes = {}
            for mode in ("frozen","adapted"):
                def step(state,goal):
                    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                    axis.edge.reject_overlap(goal,tool,bank)
                    spacing = cube.separation(rows,goal,np.subtract(goal,tool))
                    radial = axis.learned.adapter.infer(base,earlier,tool,goal)
                    first = axis.learned.infer(radial,octant,tool,goal)
                    original = axis.learned.infer(first,axis_model,tool,goal)
                    if original is not first and original["command_m"] is not None:
                        original = dict(original,branch="axis_augmented_linear")
                    decision = original if mode=="frozen" else cube.extend(original,model,tool,goal)
                    if name=="faceplate" and goal==goals[0]:
                        diagnostic = trained["faceplate_diagnostic"][part]
                        if decision!=diagnostic["original" if mode=="frozen" else "adapted"] or diagnostic["run"] is not None:
                            raise ValueError("Archived command-only entry mismatch")
                    key = source.digest([part,state,goal,decision["command_m"]])
                    if key not in runs:
                        runs[key] = rail.edge.execute(arm,state,goal,decision,measure,c["rotor_inertia_kg_m2"],face["limits"])
                    return dict(runs[key],decision=decision,baseline_decision=original,execution_key=key,
                                request=dict(tool_xyz=tool,goal_xyz=goal),training_separation=spacing)
                legs = prior.probe.ordered(start,goals,step)
                modes[mode] = dict(legs=legs,eligible=c["mass_within_cap"] and all(r["status"]=="passed" for r in legs))
            cases[part] = dict(start_sha256=c["start_sha256"],commissioning_traces=c["commissioning_traces"],
                               mass_kg=c["combined_mass_kg"],rotor_inertia_kg_m2=c["rotor_inertia_kg_m2"],
                               modes=modes,unique_executions=sum(r["run"] is not None for r in runs.values()))
        tasks[name] = dict(split=split,goals_m=goals,task_sha256=source.digest(goals),cases=cases,
                           exclusions_sha256=source.digest(bank),bank_sizes=[len(v) for v in bank])
    return dict(schema="daedalus.cube_faceplate_execution.v1",source_sha256=SHA,model_sha256=trained["model_sha256"],
                training_sha256=model["training_sha256"],baseline_sha256=model["parent_sha256"],tasks=tasks,
                design_sha256=face["design_sha256"],limits=face["limits"],mass_cap_kg=face["mass_cap_kg"],
                payload_kg=face["payload_kg"],deadlines_s=face["deadlines_s"],control_hz=32,plant_hz=256)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
