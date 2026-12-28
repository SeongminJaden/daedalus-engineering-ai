"""Register an opposite-sector index and audit the scope of existing sensor evidence."""
import json
import math

from . import embodiment_annular_tare_selection as selection

data = selection.dataset
GEOMETRY_TOL_M = 1e-12


def point(plan, angle):
    x, y, z = plan["center_m"]
    radius = plan["radius_m"]
    return [x + radius * math.cos(angle), y + radius * math.sin(angle), z]


def geometry(plan, sweep):
    start = plan["start_rad"]
    return [point(plan, start + sweep * i / 4) for i in range(5)]


def overlap(source, proposed):
    if (len(source) != 5 or len(proposed) != 5 or
            any(len(x) != 3 or not all(math.isfinite(v) for v in x) for x in [*source, *proposed])):
        raise ValueError("Expected five finite three-dimensional boundary points per index")
    def same(a, b):
        return math.dist(a, b) <= GEOMETRY_TOL_M
    prefix = 0
    for a, b, c, d in zip(source[:-1], source[1:], proposed[:-1], proposed[1:]):
        if not (same(a, c) and same(b, d)):
            break
        prefix += 1
    return dict(shared_boundary_index_pairs=[[i,j] for i,x in enumerate(source)
                                             for j,y in enumerate(proposed) if same(x,y)],
                matching_directed_index_prefix_segments=prefix,
                min_new_knot_to_prior_knot_m=min(math.dist(x,y) for x in proposed[1:] for y in source[1:]),
                nearest_prior_boundary_per_new_knot_m=[min(math.dist(x,y) for y in source) for x in proposed[1:]])


def report(root=data.w.io.ROOT):
    panel = data.w.io.read(root, *selection.SOURCE)
    arc_ref = data.w.route.prior.previous.returning.ARC
    arc = data.w.io.read(root, *arc_ref)
    parent = data.w.io.read(root, *data.fine.SOURCE)
    if (panel["sources"][data.fine.SOURCE[0]] != data.fine.SOURCE[1]
            or parent["sources"][arc_ref[0]] != arc_ref[1]):
        raise ValueError("Unlinked geometry and calibration outcomes")
    reg = arc["plan"]
    release = arc["cases"]["145.462_mm"]["start"]
    if (data.w.io.digest(release) != panel["start_sha256"] or reg["payload_kg"] != panel["payload_kg"]
            or reg["caps"] != panel["caps"] or reg["limits"] != panel["limits"]):
        raise ValueError("Task and release mismatch")
    prior = [point(reg, reg["start_rad"]), *reg["knots_m"]]
    if overlap(prior, geometry(reg,reg["sweep_rad"]))["matching_directed_index_prefix_segments"] != 4:
        raise ValueError("Archived knots disagree with arc construction")
    proposed = geometry(reg, -reg["sweep_rad"])
    registration = dict(task="annular_opposite_sector_index_return_repeat", frame="arm_base_xyz_m",
                        rule="Reverse the sign of the registered sweep about the same center, from the same station.",
                        center_m=reg["center_m"], radius_m=reg["radius_m"], start_rad=reg["start_rad"],
                        sweep_rad=-reg["sweep_rad"], xyz_boundaries_m=proposed,
                        phases=["four_arc_knots","point_to_point_return_to_station","repeat_four_arc_knots"],
                        phase_ticks=[[reg["ticks_per_knot"]]*4,[64],[reg["ticks_per_knot"]]*4],
                        rates_hz=reg["rates_hz"], release_sha256=panel["start_sha256"],
                        reference_rule="Solve four new endpoint IKs from the shared initial state; carry achieved "
                                       "q/qd/reference sequentially. Return to the registered station reference.",
                        design=panel["design"], payload_kg=panel["payload_kg"], limits=panel["limits"],
                        caps=panel["caps"], arc_cap_m=panel["arc_cap_m"], shoulder_rms_cap_nm=panel["shoulder_rms_cap_nm"],
                        nominal_spring=panel["nominal_spring"], stationary_bias_interval_nm=["-.020",".020"],
                        builds={r["build"]:r["factors"] for r in panel["pairs"]}, sensor_steps_nm=panel["step_order_nm"])
    seal = data.w.io.digest(registration)
    source_traces = {trace for ep in panel["episodes"].values() for trace in ep["trace_sha256"]}
    return dict(schema="daedalus.annular-task-transfer.v1", sources=dict([selection.SOURCE,arc_ref,data.fine.SOURCE]),
                registration=registration, registration_sha256=seal, geometry_overlap=overlap(prior, proposed),
                archived=dict(evaluation_group=panel["evaluation_group"], bias_cells=len(panel["pairs"]),
                              episodes=len(panel["episodes"]), distinct_trace_hashes=len(source_traces),
                              passing_episodes=sum(ep["passed"] for ep in panel["episodes"].values()),
                              fixed_full_bias_selection=selection.select("-.020", ".020",root=root)["selected_step_nm"]),
                proposed=dict(episode_count=0, executed_trace_count=0, transferable_route_outcome_count=0,
                              status="unassessed", selected_sensor_step_nm=None, physical_pass=None,
                              unassessed=["design-specific IK and stock checks","achieved-state motions and returns",
                                          "sampled arc and structural gates","six-second motor duty per reading"]),
                scope="One derived Cartesian route with a shared fixture, station, release and design lineage. "
                      "Geometric separation is measured against the archived index only. Source bias cells and "
                      "trace hashes count reused evidence; neither provides a new independent task trial.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
