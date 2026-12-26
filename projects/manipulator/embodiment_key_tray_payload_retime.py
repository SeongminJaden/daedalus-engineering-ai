"""One fixed 32-tick first-mark retiming of the 225 g key-tray payload step."""
import math

from . import embodiment_key_tray_payload_step as step

SOURCE = ("embodiment-key-tray-payload-step-v1.json",
          "c98d378148e5ac9df4eae3f5cc8b50bf677b220a5deea546c7cca79c82f15e15")
TICKS = 32
data = step.frontier.data


def bind(record, old):
    leg = step.initial(record)
    body = record["receipt"]["body"]
    if (old["design_sha256"]!=body["design_sha256"] or old["release_sha256"]!=data.digest(record["release"])
            or old["policy_sha256"]!=body["policy_sha256"] or old["frozen_action"]!=leg["policy"]
            or old["ik_sha256"]!=data.digest(leg["ik"]) or old["goal_m"]!=leg["goal_m"]
            or old["loaded"]["trace_sha256"]!=data.digest(old["trace"])
            or old["baseline"]!=step.summarize(leg["run"],leg["gates"],body["selection_caps"])):
        raise ValueError("Mismatch in control, design, action or trace")
    return leg


def audit():
    from . import embodiment_key_tray_20tick as sim
    pin = data.dataset.pinned
    root = data.dataset.ROOT
    parent = pin(root/SOURCE[0],SOURCE[1])
    if (parent["changed_load_kg"]!=step.PAYLOAD_KG or parent["mark_ticks"]!=step.TICKS
            or parent["rates_hz"]!=[32,256] or parent["rotor_source_sha256"]!=sim.HEAVY_SHA):
        raise ValueError("Changed parent payload or clock")
    protocol = pin(root/"embodiment-arch-commissioning-dynamics-v1.json",parent["protocol_sha256"])
    dynamics = pin(sim.payload_trial.ARCHIVE,parent["rotor_source_sha256"])
    blank = sim.source.radial.bc._changed_forearm_length(sim.source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall, old in parent["cases"].items():
        file,sha = parent["sources"][wall]
        record = pin(root/file,sha)
        leg = bind(record,old)
        body = record["receipt"]["body"]
        arm = sim.source.transfer.wall.section_arm(blank,(40,80,float(wall)))
        if sim.source.transfer.wall.properties(arm)["design_sha256"]!=old["design_sha256"] or protocol["limits"]!=body["limits"]:
            raise ValueError("Changed physical model")
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run = sim.payload_trial.movement(arm,arm,measure,leg["start"],leg["ik"]["retarget_q_rad"],leg["goal_m"],
                  TICKS,dynamics["rotor_inertia_kg_m2"],protocol,mass=step.PAYLOAD_KG)
        trace = run["trace"]
        if any(trace[0][k]!=old["trace"][0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
            raise ValueError("Changed initial handoff")
        if run["stop"] is None and math.dist(trace[-1]["reference_q_rad"],leg["ik"]["retarget_q_rad"])>1e-12:
            raise ValueError("Changed terminal reference")
        at_old = next((row for row in trace if row["tick"]==step.TICKS),None)
        cases[wall]=dict(design_sha256=old["design_sha256"],release_sha256=old["release_sha256"],
             policy_sha256=old["policy_sha256"],action=leg["policy"],ik_sha256=old["ik_sha256"],goal_m=leg["goal_m"],
             original_reference_sha256=old["reference_sha256"],retimed_reference_sha256=run["source_reference_sha256"],
             control_200g=old["baseline"],control_225g=old["loaded"],retimed=step.summarize(run,leg["gates"],body["selection_caps"]),
             old_deadline_error_m=at_old["error_m"] if at_old else None,trace=trace)
    return dict(schema="daedalus.key_tray_payload_retime.v1",parent_sha256=SOURCE[1],controls=parent["sources"],
                payload_kg=step.PAYLOAD_KG,commissioning_payload_kg=parent["starting_load_kg"],rates_hz=[32,256],
                original_ticks=step.TICKS,revised_ticks=TICKS,original_deadline_s=(80+step.TICKS)/32,
                revised_deadline_s=(80+TICKS)/32,cases=cases,
                scope="Retrospective known-load step from archived 200 g releases. Changed-load commissioning and suffix unassessed.")


if __name__=="__main__":
    print(data.dataset.prior.encoded(audit()),end="")
