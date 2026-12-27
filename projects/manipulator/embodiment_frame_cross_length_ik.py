"""Offline reciprocal transfer of joint commands using bounded recipient-model IK."""
import json
import math

from core.assembly import inverse_kinematics

from . import embodiment_frame_route_length_paths as paths

SOURCE = ("embodiment-frame-route-length-paths-v1.json",
          "9836d9c135488cd92523505789c84db30493ed85ba386d7f1586de550005c66a")
BUDGETS = (0, 1, 70)


def assess(arm, props, stock, q, motion, mass, ref, budget):
    source = paths.route.seq.prior.static.dowel
    tolerance = source.TASK["ik_tolerance_m"]
    target = motion["command_m"]
    actual = list(q)
    iterations = 0
    if budget:
        result = inverse_kinematics(arm, target, q0=q, tolerance_m=tolerance, max_iterations=budget)
        actual = result.q.tolist()
        iterations = result.iterations
    endpoint = source.endpoint(arm, props, stock, actual, target, mass, ref)
    # The IK iteration limit can be reached immediately after updating q.
    # Assess the returned endpoint by forward kinematics in every condition.
    return dict(iterations=iterations, q_rad=actual, command_error_m=endpoint["error_m"],
                registered_goal_error_m=math.dist(endpoint["tcp_m"], motion["goal_m"]),
                checks=endpoint["checks"], passed=endpoint["eligible"], load=endpoint["load"],
                stock_sha256=paths.io.digest(endpoint["stock_pairs"]),
                min_gap_mm=min(pair["distance_mm"] for pair in endpoint["stock_pairs"]))


def report():
    prior = paths.io.pinned(SOURCE)
    source = paths.route.seq.prior.static.dowel
    ref = paths.io.pinned(source.source.NOMINAL)
    if (prior["sources"].get(source.source.NOMINAL[0]) != source.source.NOMINAL[1]
            or prior["caps"] != ref["caps"] or prior["payload_kg"] != ref["payload_kg"]):
        raise ValueError("Unmatched reference")
    bc, geo = source.sim.source.radial.bc, source.sim.source.transfer.wall
    rows = []
    for recipient, change in source.LENGTHS:
        donor = "short" if recipient == "nominal" else "nominal"
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), change), tuple(ref["section_mm"]))
        props = geo.properties(arm)
        dest = prior["cases"][recipient]
        if props["design_sha256"] != dest["design"]:
            raise ValueError("Unmatched recipient geometry")
        stock = source.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for motion, leg in zip(prior["motions"], prior["cases"][donor]["legs"], strict=True):
            solver = leg["ik"]
            q = solver["retarget_q_rad"]
            if solver["position_status"] != "reached" or leg["samples"][-1]["q_rad"] != q:
                raise ValueError("Missing donor reference")
            rows.append(dict(mark=motion["mark"], donor=donor, recipient=recipient, design=dest["design"],
                             donor_reference_sha256=paths.io.digest(q), donor_static_path=leg["status"],
                             short_trace_sha256=motion["trace_sha256"], command_m=motion["command_m"],
                             goal_m=motion["goal_m"], budgets={str(k): assess(
                                 arm, props, stock, q, motion, dest["mass_kg"], ref, k) for k in BUDGETS}))
    return dict(schema="daedalus.frame_cross_length_ik.v1", sources=dict((SOURCE, source.source.NOMINAL)),
                model=prior["model"], caps=prior["caps"], payload_kg=prior["payload_kg"],
                displacement_limit_m=ref["limits"]["displacement_limit_m"], position_tolerance_m=source.TASK["ik_tolerance_m"],
                design_mass_kg={k:v["mass_kg"] for k,v in prior["cases"].items()}, budgets=BUDGETS, rows=rows,
                scope="Retrospective three shared short-issued commands (two dowels and ceramic). "
                "Independent endpoint counterfactuals copy each other length's geometric IK references, "
                "including references from a failed static path. Single-seed recipient-model position IK, "
                "unchanged parent solver damping and step limit. No learned morphology adaptation, "
                "recipient policy requery, path, dynamics, or hardware assessment.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
