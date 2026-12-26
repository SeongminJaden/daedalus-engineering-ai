"""Select a fixed 32-tick allocation on a spacer pair before scoring reused manifold evidence."""
import json

from . import embodiment_manifold_port_transfer as parent

design = parent.design
archive_phase = design.prior.phase
pin = parent.source.radial.previous.pinned
digest = parent.source.digest
ARCHIVE = parent.ARCHIVE.with_name("embodiment-manifold-schedule-research-v1.json")
MANIFOLD_SHA = "80a7396a981e3a20d00e10b50059161cb1174d58980c44199c5faf396f87ce36"
CAPS = {"deadline_s": 3.5, "requested_nm": 4.0, "stress_pa": 95000.0}


def seal(options):
    result = design.prior.select(options, [200], CAPS)
    body = dict(development_sources=[parent.DECISION_SHA, parent.SLOW_SHA, parent.HEAVY_SHA],
                options_sha256=digest(options), decision=result)
    return dict(body=body, sha256=digest(body))


def development():
    prior = pin(design.ARCHIVE, parent.DECISION_SHA)
    payload = pin(parent.payload_trial.ARCHIVE, parent.HEAVY_SHA)
    slow = pin(ARCHIVE.with_name("embodiment-spacer-payload-20tick-v1.json"), parent.SLOW_SHA)
    protocol_name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(protocol_name), parent.prep.commission.PINS[protocol_name])
    if (slow["source_sha256"] != parent.HEAVY_SHA or slow["limits"] != protocol["limits"]
            or payload["goals_mm"] != slow["goals_mm"] or payload["policy_sha256"] != slow["policy_sha256"]
            or slow["bank_sha256"] != payload["bank_sha256"] or slow["payload_kg"] != .2):
        raise ValueError("Incompatible development episodes")
    bc = parent.source.radial.bc
    donor = bc._changed_forearm_length(bc.build_arm(), -.02)
    wall_model = parent.source.transfer.wall
    controller = wall_model.section_arm(donor, (40, 80, 4.0))
    options = {}
    evidence = {}
    for wall in ("3.9", "4.0"):
        arm = controller if wall == "4.0" else wall_model.section_arm(donor, (40, 80, 3.9))
        stock = parent.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        baseline = prior["options"][wall + "/16"]
        case = slow["outcomes"][wall]
        if (baseline["design_sha256"] != wall_model.properties(arm)["design_sha256"]
                or case["release_sha256"] != digest(payload["outcomes"][wall]["release"])):
            raise ValueError("Changed design or achieved release")
        fixed = dict(mass_kg=baseline["mass_kg"], design_sha256=baseline["design_sha256"],
                     release_sha256=case["release_sha256"])
        options[wall + "/16-16"] = dict(**fixed, loads={"200": baseline["phases"]})
        entry, exit_leg = case["legs"]
        phases = dict(prior["options"][wall + "/20"]["phases"])
        first, start = archive_phase(entry["run"], payload["outcomes"][wall]["release"], 20, design.prior.MARK)
        if (first != phases["mark_1"] or start is None or start != exit_leg["start"]
                or exit_leg["goal_m"] != [v/1000 for v in slow["goals_mm"][1]]
                or exit_leg["reason"] is not None or exit_leg["policy"]["command_m"] is None
                or exit_leg["ik"]["position_status"] != "reached" or not exit_leg["ik"]["within_joint_limits"]):
            raise ValueError("Saved exit request is incompatible with the 20-tick entry")
        run = parent.payload_trial.movement(arm, controller, stock, start, exit_leg["ik"]["retarget_q_rad"],
            exit_leg["goal_m"], 12, payload["rotor_inertia_kg_m2"], protocol, mass=.2)
        phases["mark_2"], _ = archive_phase(run, start, 12, design.prior.MARK)
        options[wall + "/20-12"] = dict(**fixed, loads={"200": phases})
        evidence[wall] = dict(start_sha256=digest(start), request_sha256=digest(exit_leg["request"]),
                              policy_sha256=digest(exit_leg["policy"]), ik_sha256=digest(exit_leg["ik"]),
                              entry_trace_sha256=entry["run"]["trace_sha256"], exit_run=run)
    return options, evidence


def audit():
    options, evidence = development()
    receipt = seal(options)
    chosen = receipt["body"]["decision"]["choice"]
    control = pin(parent.ARCHIVE, MANIFOLD_SHA)
    if (control["commissioning_source_sha256"] != parent.HEAVY_SHA or control["payload_kg"] != .2
            or control["decision"]["body"]["caps"] != CAPS
            or control["evaluation_schedule_ticks"] != [16, 16]):
        raise ValueError("Incompatible transfer evidence")
    score = None
    if chosen and chosen.endswith("/16-16"):
        wall = chosen.split("/")[0]
        if digest(control["outcomes"][wall]["release"]) != options[chosen]["release_sha256"]:
            raise ValueError("Evaluation start mismatch")
        score = control["heldout_scores"][wall + "/16"]
    return dict(schema="daedalus.manifold_schedule_research.v1", development_goals_mm=[[444,174,36],[444,187,27]],
                allocation_ticks=[[16,16],[20,12]], controller_hz=32, plant_hz=256, payload_g=200,
                development_options=options, new_exit_evidence=evidence, receipt=receipt,
                transfer=dict(source_sha256=MANIFOLD_SHA, goals_mm=control["goals_mm"], choice=chosen,
                              score=score, policy_sha256=control["policy_sha256"],
                              split="retrospective reuse; prior manifold failure motivated schedule study"))


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
