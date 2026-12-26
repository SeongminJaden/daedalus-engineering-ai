"""Compare the archived 200 g first mark with a fixed 225 g load applied at release."""
from . import embodiment_key_tray_schedule_frontier as frontier

PAYLOAD_KG = .225
TICKS = 20


def summarize(run, gates, caps):
    checks = {name:run["checks"][name] for name in gates}
    checks.update(peak_stress=run["stress_pa"]<=caps["stress_pa"],
                  peak_request=run["peak_requested_nm"]<=caps["requested_nm"])
    return dict(passed=all(checks.values()),checks=checks,trace_sha256=run["trace_sha256"],
                stock_sha256=run["stock_sha256"],error_m=run["trace"][-1]["error_m"],
                peak_requested_nm=run["peak_requested_nm"],clipped_ticks=run["clipped_commands"],
                peak_applied_nm=max(abs(x) for row in run["trace"] if row["command"] for x in row["command"]["applied_nm"]),
                stress_pa=run["stress_pa"],displacement_m=run["displacement_m"],min_gap_mm=run["min_gap_mm"],
                stop=run["stop"],terminal_diagnostics={k:v for k,v in run["checks"].items() if k not in gates})


def initial(record):
    leg = record["legs"][0]
    run = leg["run"]
    if (record["release"]!=leg["start"] or leg["reason"] is not None or leg["status"]!="passed"
        or leg["policy"]["status"]!="issued" or not leg["ik"]["within_joint_limits"] or run["ticks"]!=TICKS
        or frontier.data.digest(run["trace"])!=run["trace_sha256"] or run["trace_sha256"]!=record["phases"]["mark_1"]["trace_sha256"]):
        raise ValueError("Different first mark, exclusion decision, trace or release")
    return leg


def audit():
    from . import embodiment_key_tray_20tick as sim
    pin = frontier.data.dataset.pinned
    root = frontier.data.dataset.ROOT
    pairs = {wall:pin(root/f,sha) for wall,(f,sha) in frontier.SLOW.items()}
    baseline = pin(root/"embodiment-key-tray-dataset-v1.json",frontier.BASE_SHA)
    frontier.bind(baseline,pairs)
    protocol_name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol_sha = sim.prep.commission.PINS[protocol_name]
    protocol = pin(root/protocol_name,protocol_sha)
    dynamics = pin(sim.payload_trial.ARCHIVE,sim.HEAVY_SHA)
    donor = sim.source.radial.bc._changed_forearm_length(sim.source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,record in pairs.items():
        leg = initial(record)
        body = record["receipt"]["body"]
        arm = sim.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        if (sim.source.transfer.wall.properties(arm)["design_sha256"]!=body["design_sha256"]
            or protocol["limits"]!=body["limits"] or body["task"]["payload_kg"]!=.2
            or set(leg["gates"])!=sim.design.prior.MARK):
            raise ValueError("Changed plant, payload, or task gates")
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run = sim.payload_trial.movement(arm,arm,measure,leg["start"],leg["ik"]["retarget_q_rad"],
                  leg["goal_m"],TICKS,dynamics["rotor_inertia_kg_m2"],protocol,mass=PAYLOAD_KG)
        control = leg["run"]
        if (run["source_reference_sha256"]!=control["source_reference_sha256"]
            or any(run["trace"][0][k]!=control["trace"][0][k] for k in ("q_rad","qd_rad_s","reference_q_rad"))):
            raise ValueError("Changed initial state or prescribed reference")
        cases[wall]=dict(design_sha256=body["design_sha256"],release_sha256=body["release_sha256"],
              policy_sha256=body["policy_sha256"],frozen_action=leg["policy"],goal_m=leg["goal_m"],
              ik_sha256=frontier.data.digest(leg["ik"]),reference_sha256=run["source_reference_sha256"],
              baseline=summarize(control,leg["gates"],body["selection_caps"]),
              loaded=summarize(run,leg["gates"],body["selection_caps"]),trace=run["trace"])
    return dict(schema="daedalus.key_tray_payload_step.v1",sources=frontier.SLOW,paired_source_sha256=frontier.BASE_SHA,
                protocol_sha256=protocol_sha,rotor_source_sha256=sim.HEAVY_SHA,starting_load_kg=.2,
                changed_load_kg=PAYLOAD_KG,rates_hz=[32,256],mark_ticks=TICKS,mark_duration_s=TICKS/32,
                elapsed_including_donor_commissioning_s=(80+TICKS)/32,cases=cases,
                scope="Ideal known TCP point mass changed at release without impulse. Fixed frozen action, unchanged "
                      "feedback gains and payload-aware feedforward. Changed-load commissioning and second mark unassessed.")


if __name__=="__main__":
    print(frontier.data.dataset.prior.encoded(audit()),end="")
