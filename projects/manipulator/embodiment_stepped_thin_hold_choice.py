"""Check fixed release deadlines on one continuous 150 g commissioning hold."""
import json
from . import embodiment_stepped_thin_commission as prior

SOURCE_SHA = "1012d55c8ec8e18f45ea5ca956ce53be259938567dac6809b8a617d5654460f5"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-stepped-thin-hold-choice-v1.json")
HOLD_TICKS = (16, 32, 64)
PATH_CHECKS = {"completed", "unclipped", "stock", "stress_pa", "displacement_m"}
END_CHECKS = {"tracking", "terminal_joint", "terminal_speed"}


def summarize(parts, movement_ticks):
    last = parts[-1]
    if any(set(p["checks"]) != PATH_CHECKS | END_CHECKS for p in parts):
        raise ValueError("Unrecognized release checks")
    checks = {k: all(p["checks"][k] for p in parts) for k in PATH_CHECKS}
    checks.update({k: last["checks"][k] for k in END_CHECKS})
    ticks = sum(p["ticks"] for p in parts)
    return dict(hold_ticks=ticks, elapsed_s=(movement_ticks + ticks)/32,
                checks=checks, passed=all(checks.values()),
                joint_error_rad=last["joint_error_rad"], tcp_error_m=last["trace"][-1]["error_m"],
                terminal_speed_rad_s=last["terminal_speed_rad_s"],
                stress_pa=max(p["stress_pa"] for p in parts),
                displacement_m=max(p["displacement_m"] for p in parts),
                min_gap_mm=min(p["min_gap_mm"] for p in parts),
                peak_requested_nm=max(p["peak_requested_nm"] for p in parts),
                clipped_commands=sum(p["clipped_commands"] for p in parts),
                segment_trace_sha256=[p["trace_sha256"] for p in parts])


def audit():
    pin = prior.source.radial.previous.pinned
    source = pin(prior.ARCHIVE, SOURCE_SHA)
    nominal = pin(prior.rivet.ARCHIVE, source["commissioning_control_sha256"])["cases"]["4.0"]
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol_sha = prior.prep.commission.PINS[name]
    protocol = pin(ARCHIVE.with_name(name), protocol_sha)
    keyed = pin(prior.previous.ARCHIVE, prior.coverage.study.SHA)
    inertia = keyed["identities"][prior.trial.SPEC["drive"]]["inertia_kg_m2"]
    donor = prior.source.radial.bc._changed_forearm_length(prior.source.radial.bc.build_arm(), -.02)
    plant, controller = [prior.source.transfer.wall.section_arm(donor, (40, 80, w)) for w in (3.9, 4.)]
    for arm, field in [(plant,"plant_design_sha256"), (controller,"controller_design_sha256")]:
        if prior.source.transfer.wall.properties(arm)["design_sha256"] != source[field]:
            raise ValueError("Commissioning geometry changed")
    if (source["limits"] != protocol["limits"] or source["payload_kg"] != prior.replay.payload.MASS
            or nominal["design_sha256"] != source["controller_design_sha256"]):
        raise ValueError("Changed commissioning controls")
    setup = protocol["cases"]["short"]
    move = source["movement"]
    state = prior.advance(move, source["folded_start"], prior.rivet.commission.commission.MOTION_GATES)
    first = source["hold"]
    if first["ticks"] != HOLD_TICKS[0] or prior.advance(first, state, first["checks"]) is not None:
        raise ValueError("Previous failed hold mismatch")
    measure = prior.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
    parts = [first]
    rows = [summarize(parts, move["ticks"])]
    for prev, end in zip(HOLD_TICKS, HOLD_TICKS[1:]):
        state = prior.prep.baseline.parity.state(parts[-1]["trace"][-1])
        if not parts[-1]["checks"]["completed"] or state["reference_q_rad"] != setup["target_q_rad"]:
            raise ValueError("Incomplete preceding hold segment or changed reference")
        run = prior.replay.movement(plant, controller, measure, state, setup["target_q_rad"],
                                    setup["target_tcp_m"], end-prev, inertia, protocol)
        prior.advance(run, state, ["completed"])
        parts.append(run)
        rows.append(summarize(parts, move["ticks"]))
    choice = next((row["hold_ticks"] for row in rows if row["passed"]), None)
    if choice is not None:
        raise ValueError("Qualifying release requires actual-state downstream replay before publication")
    return dict(schema="daedalus.stepped_thin_hold_choice.v1", parent_sha256=SOURCE_SHA,
                protocol_sha256=protocol_sha, nominal_sha256=source["commissioning_control_sha256"],
                drive_source_sha256=prior.coverage.study.SHA, rotor_inertia_kg_m2=inertia,
                plant_sha256=source["plant_design_sha256"], controller_sha256=source["controller_design_sha256"],
                payload_kg=source["payload_kg"], policy_sha256=source["model_sha256"], limits=source["limits"],
                joint_endpoint_limit_rad=protocol["joint_endpoint_limit_rad"],
                terminal_speed_limit_rad_s=protocol["terminal_speed_limit_rad_s"],
                movement_trace_sha256=move["trace_sha256"], move_ticks=move["ticks"], hold_ticks=HOLD_TICKS,
                nominal=summarize([nominal["hold"]],nominal["movement"]["ticks"]), candidates=rows,
                selected_ticks=choice, extra_segments=parts[1:], release=None, approach=source["approach"],
                mark=source["mark"])


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
