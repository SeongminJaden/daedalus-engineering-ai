"""Independent ordered two-dowel inspection with two sealed policies and two commissioned drives."""
import json
from core.assembly import forward_kinematics
from . import embodiment_rail_axis_adapter as prior

edge, source = prior.edge, prior.source
SHA = "a9a34f021c6a582dadfd1c6fa855ab0d41d7dea557a8a1a3d4af346a388ba8a8"
SITES = (("first_dowel", [.4505, .1965, .02325]), ("second_dowel", [.4635, .1905, .02825]))
ARCHIVE = prior.ARCHIVE.with_name("embodiment-dowel-axis-transfer-v1.json")


def sequence(start, step):
    rows = []
    for index, (name, goal) in enumerate(SITES):
        row = dict(site=name, goal_m=goal, deadline_s=(index+1)/2, start=start, outcome=None, status="blocked")
        rows.append(row)
        if start is None:
            continue
        outcome = step(start, goal)
        row.update(outcome=outcome, status=outcome["status"])
        if row["status"] == "passed":
            run = outcome["run"]
            trace = run["trace"]
            if (not all(run["checks"].values()) or trace[-1]["tick"] != 16
                    or source.digest(trace) != run["trace_sha256"]
                    or any(trace[0][k] != start[k] for k in prior.rail.STATE)):
                raise ValueError("Unverified achieved handoff")
            start = {k: trace[-1][k] for k in prior.rail.STATE}
        else:
            start = None
    return rows


def audit():
    pin = source.radial.previous.pinned
    sealed = pin(prior.ARCHIVE, SHA)
    rail = pin(prior.rail.ARCHIVE, sealed["source_rail_sha256"])
    parents = {n: pin(ARCHIVE.with_name(n), h) for n, h in sealed["source_hashes"].items()}
    earlier = parents["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    radial = parents[source.radial.ARCHIVE.name]["model"]
    octant = parents[prior.learned.ARCHIVE.name]["model"]
    axis = sealed["model"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40, 80, 3.5))
    if (source.digest(axis) != sealed["model_sha256"] or source.digest(octant) != axis["source_octant_sha256"]
            or source.digest(radial) != earlier["base_sha256"]
            or source.transfer.wall.properties(arm)["design_sha256"] != sealed["design_sha256"]):
        raise ValueError("Incompatible sealed policies or arm")
    bank = edge.exclusions([rail, sealed, *parents.values()])
    edge.reject_overlap(SITES[1][1], SITES[0][1], bank)
    if tuple(SITES[0][1]) in bank[0]:
        raise ValueError("Repeated first target")
    parts = edge.prior.transfer.prior.sizing.references()
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases = {}
    for part, c in rail["cases"].items():
        start = c["legs"][0]["start"]
        if source.digest(start) != sealed["cases"][part]["start_sha256"]:
            raise ValueError("Different commissioned release")
        cases[part] = dict(start_sha256=source.digest(start), policies={})
        cache = {}
        for policy in ("octant", "axis"):
            def step(state, goal):
                tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
                edge.reject_overlap(goal, tool, bank)
                base = prior.learned.adapter.infer(radial, earlier, tool, goal)
                original = prior.learned.infer(base, octant, tool, goal)
                decision = original
                if policy == "axis" and original["command_m"] is None:
                    decision = prior.learned.infer(original, axis, tool, goal)
                    if decision["command_m"] is not None:
                        decision = dict(decision, branch="axis_augmented_linear")
                key = source.digest([part, state, goal, decision["command_m"]])
                if key not in cache:
                    cache[key] = edge.execute(arm, state, goal, decision, measure,
                                             parts[part]["ideal_output_rotor_inertia_kg_m2"], sealed["limits"])
                return dict(cache[key], decision=decision, request=dict(tool_xyz=tool, goal_xyz=goal))
            rows = sequence(start, step)
            cases[part]["policies"][policy] = dict(legs=rows, passed=sum(r["status"]=="passed" for r in rows), required=2)
    return dict(schema="daedalus.dowel_axis_transfer.v1",family="ordered_dowel_witness_inspection",
                split="predeclared_authored_evaluation",sites=SITES,task_sha256=source.digest(SITES),
                frame=rail["frame"],payload_kg=sealed["payload_kg"],design_sha256=sealed["design_sha256"],
                model_sha256=dict(octant=source.digest(octant),axis=source.digest(axis)),limits=sealed["limits"],
                control_hz=32,plant_hz=256,overlap_bank_sha256=source.digest(bank),source_sha256=SHA,
                source_hashes={prior.rail.ARCHIVE.name:sealed["source_rail_sha256"],**sealed["source_hashes"]},cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
