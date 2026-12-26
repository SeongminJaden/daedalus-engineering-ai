"""Training-only cube rotations and an offline paired two-point cartridge fixture."""
import itertools
import math
import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_dowel_gauge_replay as replay

source, io, sim = replay.source, replay.io, replay.sim
DOWEL = ("embodiment-dowel-gauge-replay-v1.json",
         "cca6c10c3283863a50ef115b286485fe4815803dd1b07ada0f708c0ab2ea4e07")
FIXTURE = dict(family="cartridge_retainer_two_marks", frame="robot_base", origin_mm=[448, 191, 40],
               offsets_mm=[[0, 0, 0], [10, 10, -4]], mode="independent requests at one achieved TCP")
SPACING = .004


def fit(rows, axial):
    body = axial["body"]
    if (io.digest(body) != axial["sha256"] or body["split"] != "synthetic_train"
            or io.digest(rows) != body["parent_rows_sha256"] or len(rows) != 8):
        raise ValueError("Unverified training split or source")
    x = np.asarray([r["delta_m"] for r in rows])
    y = np.asarray([r["label_m"] for r in rows])
    gains = [float(np.sum(np.delete(x,i,0)*np.delete(y,i,0))/np.sum(np.delete(x,i,0)**2)) for i in range(8)]
    if not np.allclose(y, x*np.array(gains)[:, None], atol=1e-12, rtol=0):
        raise ValueError("Training labels fail held-corner isotropy check")
    gain = float(np.sum(x*y)/np.sum(x*x))
    radius = body["radius_m"]
    origin = np.asarray(rows[0]["tool_xyz"])
    added = []
    for a, b in itertools.combinations(range(3), 2):
        for signs in itertools.product((-1, 1), repeat=2):
            direction = np.zeros(3)
            direction[[a,b]] = np.asarray(signs)*radius/math.sqrt(2)
            added.append(dict(tool_xyz=origin.tolist(), delta_m=direction.tolist(), goal_m=(origin+direction).tolist(),
                              label_m=(gain*direction).tolist()))
    all_rows = rows + body["synthetic_equivalents"] + added
    xx, yy = (np.asarray([r[k] for r in all_rows]) for k in ("delta_m", "label_m"))
    matrix, _, rank, _ = np.linalg.lstsq(xx, yy, rcond=None)
    if rank != 3 or not np.allclose(xx@matrix, yy, atol=1e-12, rtol=0):
        raise ValueError("Inconsistent rotated labels")
    result = dict(schema="daedalus.cube_face_diagonal_adapter.v1", split="synthetic_train",
                  parent_sha256=axial["sha256"], train_sha256=io.digest(all_rows), teacher_sha256=body["teacher_sha256"],
                  source_rows_sha256=io.digest(rows), radius_m=radius, added=added, matrix=matrix.tolist(),
                  facets=ConvexHull(xx).equations.tolist(), boundary_guard_m=body["boundary_guard_m"])
    return dict(body=result, sha256=io.digest(result))


def extend(model, original, tool, goal):
    if io.digest(model["body"]) != model["sha256"]:
        raise ValueError("Changed frozen model")
    if original["command_m"] is not None or original["status"] != "abstained":
        return original
    delta = np.subtract(goal, tool)
    facets = np.asarray(model["body"]["facets"])
    margin = float(max(facets[:,:3]@delta + facets[:,3]))
    issued = margin <= model["body"]["boundary_guard_m"]
    return dict(status="issued" if issued else "abstained", branch="cube_face_diagonal" if issued else None,
                command_m=(tool + delta@model["body"]["matrix"]).tolist() if issued else None, margin_m=margin)


def audit():
    training = io.pinned(source.base.adapter.TRAIN)
    axial = io.pinned(source.base.ADAPTER)["model"]
    rows = training["train_rows"]
    model = fit(rows, axial)
    goals = [[(v+d)/1000 for v,d in zip(FIXTURE["origin_mm"], off, strict=True)] for off in FIXTURE["offsets_mm"]]
    seal = io.digest([FIXTURE, goals, model["sha256"], source.NOMINAL, SPACING])
    # Development outcomes are loaded only after the training and fixture seals exist.
    dev = io.pinned(DOWEL)
    donor = io.pinned(source.NOMINAL)
    fixture = io.pinned(source.base.adapter.EVALUATION)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    added_history = sim.axis.edge.exclusions([dict(goal_m=l["goal_m"], tool_m=l["tool_m"])
                         for l in donor["legs"]+[t["outcome"] for t in dev["trials"]]])
    bank = [sorted(set(a).union(b)) for a,b in zip(bank, added_history, strict=True)]
    state = donor["release"]
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(donor["section_mm"]))
    tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    if (geo.properties(arm) != donor["properties"] or io.digest(trained["model"]) != axial["body"]["parent_sha256"]
            or io.digest(state) != dev["protocol"]["release_sha256"] or axial["sha256"] != dev["protocol"]["model_sha256"]
            or any(t["outcome"]["start"] != state or t["outcome"]["tool_m"] != tool for t in dev["trials"])):
        raise ValueError("Different release, geometry or parent policy")
    samples = rows + axial["body"]["synthetic_equivalents"] + model["body"]["added"]

    def score(goal, fresh, archived=None):
        delta = np.subtract(goal, tool)
        spacing = dict(goal_m=min(math.dist(goal,r["goal_m"]) for r in samples),
                       delta_m=min(math.dist(delta,r["delta_m"]) for r in samples))
        row = dict(goal_m=goal, delta_m=delta.tolist(), spacing=spacing, parent=None, adapted=None,
                   command_error_m=None, physical=None)
        if fresh:
            try:
                sim.axis.edge.reject_overlap(goal, tool, bank)
            except ValueError:
                return dict(row, status="excluded_history")
        if min(spacing.values()) < SPACING:
            return dict(row, status="excluded_training")
        earlier = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                              docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"], tool, goal)
        octant = sim.axis.learned.infer(earlier, docs[sim.axis.learned.ARCHIVE.name]["model"], tool, goal)
        axis = sim.axis.learned.infer(octant, docs[sim.axis.ARCHIVE.name]["model"], tool, goal)
        if axis is not octant and axis["command_m"] is not None:
            axis = dict(axis, branch="axis_augmented_linear")
        parent = source.base.adapter.query(axial, sim.cube.extend(axis, trained["model"], tool, goal), tool, goal, SPACING)
        if archived is not None and archived != parent:
            raise ValueError("Archived development decision changed")
        adapted = extend(model, parent, tool, goal)
        return dict(row, parent=parent, adapted=adapted, status=adapted["status"],
                    command_error_m=math.dist(goal, adapted["command_m"]) if adapted["command_m"] is not None else None)

    return dict(schema="daedalus.cartridge_diagonal_policy_evaluation.v1", fixture=FIXTURE, fixture_sha256=seal,
                model=model, achieved_tool_m=tool, release_sha256=io.digest(state), spacing_limit_m=SPACING,
                sources=dict([DOWEL, source.NOMINAL, source.base.adapter.TRAIN, source.base.ADAPTER, source.base.adapter.EVALUATION]),
                history_sha256=io.digest(bank), fresh_authored=[score(g, True) for g in goals],
                reused_dowel=[score(t["outcome"]["goal_m"], False, t["outcome"]["decision"]) for t in dev["trials"]],
                scope="Offline commands from a shared simulated release. New fixture positions; prior release and training family reused.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
