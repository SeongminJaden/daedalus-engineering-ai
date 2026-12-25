"""Train on a separate Cartesian cube, seal the model, and score two sensor-carrier datums."""
import itertools
import json
import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_faceplate_drive_transfer as prior

axis, source, rail = prior.axis, prior.source, prior.rail
ARCHIVE = prior.ARCHIVE.with_name("embodiment-cube-datum-adapter-v1.json")
FACE_SHA = "19a930a61027c7c554012b21da613b9b715d06ba7d6ad1dfa5eb9aedd9eab23f"
PARENT_MODEL = "566dbbf7f953f8076a3faaeb410fc2287dd40467fed9660c241d012a85ae54c1"
GOALS = ([.444,.187,.021],[.457,.179,.029])
SPACING_M = .004


def fit():
    origin = np.array([.330,.115,.090])
    teacher = source.radial.bc.teacher()
    rows = []
    for corner in itertools.product((-.018,.018),repeat=3):
        delta = np.array(corner)
        rows.append(dict(tool_xyz=origin.tolist(),goal_m=(origin+delta).tolist(),
                         delta_m=delta.tolist(),label_m=(teacher["gain"]*delta).tolist()))
    x = np.array([r["delta_m"] for r in rows])
    y = np.array([r["label_m"] for r in rows])
    matrix, _, rank, _ = np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or not np.allclose(x@matrix,y,rtol=0,atol=1e-14):
        raise ValueError("Incomplete training geometry")
    model = dict(schema="daedalus.cube_displacement_adapter.v1",split="synthetic_train",
                 training_family="calibration_cube_corner_jogs",teacher_sha256=teacher["content_sha256"],
                 training_sha256=source.digest(rows),parent_sha256=PARENT_MODEL,matrix=matrix.tolist(),
                 facets=ConvexHull(x).equations.tolist(),boundary_guard_m=1e-12)
    return model, rows


def separation(rows,goal,delta=None):
    def nearest(key,point):
        return min(float(np.linalg.norm(np.subtract(r[key],point))) for r in rows)
    gap = dict(goal_m=nearest("goal_m",goal))
    if delta is not None:
        gap["delta_m"] = nearest("delta_m",delta)
    if min(gap.values()) < SPACING_M:
        raise ValueError("Evaluation too near a training point or displacement")
    return gap


def extend(original,model,tool,goal):
    if original["command_m"] is not None:
        return original
    delta = np.subtract(goal,tool)
    facets = np.asarray(model["facets"])
    margin = float(max(facets[:,:3]@delta + facets[:,3]))
    if margin > model["boundary_guard_m"]:
        return dict(status="abstained",command_m=None,branch=None,margin_m=margin)
    return dict(status="issued",command_m=(tool+delta@model["matrix"]).tolist(),
                branch="cube_teacher_fit",margin_m=margin)


def audit():
    model, rows = fit()
    sealed_sha = source.digest(model)
    pin = source.radial.previous.pinned
    face = pin(prior.ARCHIVE, FACE_SHA)
    docs = {name:pin(ARCHIVE.with_name(name),sha) for name,sha in face["sources"].items()}
    axis_model = docs[axis.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    if source.digest(axis_model)!=model["parent_sha256"] or face["policy_sha256"]!=model["parent_sha256"]:
        raise ValueError("Parent policy mismatch")
    bank = axis.edge.exclusions([face,*docs.values(),*[{"goal_m":g} for d in docs.values()
                                  for g in d.get("goals",[]) if axis.edge.coordinates(g)]])
    for g in (*prior.GOALS,*GOALS):
        separation(rows,g)
    face_diagnostic = {}
    for part,c in face["cases"].items():
        request = c["legs"][0]["outcome"]["request"]
        original = c["legs"][0]["outcome"]["decision"]
        face_diagnostic[part] = dict(
            scope="reused_faceplate_development_static_request", start_sha256=c["start_sha256"],
            separation=separation(rows,request["goal_xyz"],np.subtract(request["goal_xyz"],request["tool_xyz"])),
            original=original, adapted=extend(original,model,request["tool_xyz"],request["goal_xyz"]), run=None)
    for g in GOALS:
        if any(np.allclose(g,k,rtol=0,atol=1e-12) for k in bank[0]):
            raise ValueError("Reused task goal")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"]!=face["design_sha256"]:
        raise ValueError("Different arm")
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases = {}
    for part, c in face["cases"].items():
        start = c["legs"][0]["start"]
        if source.digest(start)!=c["start_sha256"]:
            raise ValueError("Release mismatch")
        policies = {}
        cache = {}
        for mode in ("frozen","adapted"):
            def step(state,goal):
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,bank)
                gap = separation(rows,goal,np.subtract(goal,tool))
                base = axis.learned.adapter.infer(radial,earlier,tool,goal)
                first = axis.learned.infer(base,octant,tool,goal)
                original = axis.learned.infer(first,axis_model,tool,goal)
                if original is not first and original["command_m"] is not None:
                    original = dict(original,branch="axis_augmented_linear")
                decision = original if mode=="frozen" else extend(original,model,tool,goal)
                key = source.digest([part,state,goal,decision["command_m"]])
                if key not in cache:
                    cache[key] = rail.edge.execute(arm,state,goal,decision,measure,c["rotor_inertia_kg_m2"],face["limits"])
                return dict(cache[key],decision=decision,baseline_decision=original,
                            execution_key=key,request=dict(tool_xyz=tool,goal_xyz=goal),training_separation=gap)
            legs = prior.probe.ordered(start,GOALS,step)
            policies[mode] = dict(legs=legs,eligible=c["combined_mass_kg"]<=face["mass_cap_kg"]
                                  and all(l["status"]=="passed" for l in legs))
        cases[part] = dict(policies=policies,start_sha256=c["start_sha256"],commissioning_traces=c["commissioning_traces"],
                           combined_mass_kg=c["combined_mass_kg"],rotor_inertia_kg_m2=c["rotor_inertia_kg_m2"])
    return dict(schema="daedalus.cube_datum_adapter.v1",train_rows=rows,model=model,model_sha256=sealed_sha,
                faceplate_source_sha256=FACE_SHA,faceplate_diagnostic=face_diagnostic,spacing_limit_m=SPACING_M,
                family="ordered_sensor_carrier_datums",split="authored_evaluation",goals_m=GOALS,
                task_sha256=source.digest(GOALS),payload_kg=face["payload_kg"],design_sha256=face["design_sha256"],
                control_hz=32,plant_hz=256,limits=face["limits"],mass_cap_kg=face["mass_cap_kg"],cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
