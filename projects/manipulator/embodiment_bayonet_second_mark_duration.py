"""Select the earliest passing second-mark schedule on a fixed three-duration grid."""
import json
from . import embodiment_bayonet_wall_second_mark as second

source, prep = second.source, second.prep
SHA = "c8a9ef59ecc3b4d914e7307c56d8d671906f4ab7aaff3c918c2e787055ece553"
ARCHIVE = second.ARCHIVE.with_name("embodiment-bayonet-second-mark-duration-v1.json")
TICKS = (32, 48, 64)
GATES = second.choice.GATES


def select(rows):
    if sorted(r["ticks"] for r in rows) != list(TICKS):
        raise ValueError("Incomplete or duplicate duration roster")
    return min((r["ticks"] for r in rows if r["gates"].keys() == GATES
                and all(v is True for v in r["gates"].values())), default=None)


def audit():
    pin = source.radial.previous.pinned
    old = pin(second.ARCHIVE, SHA)
    prefix = pin(second.choice.ARCHIVE, second.SHA)
    selected_first = second.checked_handoff(prefix)
    start = prefix["handoff"]
    entry = old["second_mark"]
    control = entry["run"]
    endpoint = entry["ik"]["retarget_q_rad"]
    if (old["prefix_sha256"] != second.SHA or old["first_mark_trace_sha256"] != selected_first["run"]["trace_sha256"]
            or old["start"] != start or old["start_sha256"] != source.digest(start)
            or any(old[key] != prefix[key] for key in ("identity","limits","task_sha256","policy_sha256"))
            or old["start_s"] != 6. or source.digest(control["trace"]) != control["trace_sha256"]
            or control["trace"][-1]["reference_q_rad"] != endpoint or control["checks"].keys() != GATES
            or {k for k,v in control["checks"].items() if not v} != {"tracking","unclipped"}):
        raise ValueError("Inconsistent first-mark release, second-mark endpoint or failed control")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40,80,4.))
    if source.transfer.wall.properties(arm)["design_sha256"] != old["identity"]["arm_sha256"]:
        raise ValueError("Assembly mismatch")
    measure = prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(name), prep.commission.PINS[name])
    setup = dict(protocol,limits=old["limits"])
    rows = []
    for ticks in TICKS:
        run = prep.movement(arm,measure,start,endpoint,old["request"]["goal_xyz"],ticks,
                            old["identity"]["inertia_kg_m2"],setup)
        gates = {k:run["checks"][k] for k in sorted(GATES)}
        rows.append(dict(ticks=ticks,deadline_s=old["start_s"]+ticks/32,gates=gates,run=run,
                         original_deadline_error_m=next((r["error_m"] for r in run["trace"] if r["tick"]==16),None)))
    selected = select(rows)
    release = next((prep.baseline.parity.state(r["run"]["trace"][-1]) for r in rows if r["ticks"]==selected),None)
    return dict(schema="daedalus.bayonet_second_mark_duration.v1",baseline_sha256=SHA,prefix_sha256=second.SHA,
                first_mark_trace_sha256=old["first_mark_trace_sha256"],start_sha256=old["start_sha256"],
                identity=old["identity"],task_sha256=old["task_sha256"],policy_sha256=old["policy_sha256"],
                limits=old["limits"],request=old["request"],decision=entry["decision"],ik_sha256=source.digest(entry["ik"]),
                start_s=old["start_s"],original_deadline_s=old["deadline_s"],
                control={k:control[k] for k in ("checks","trace_sha256","clipped_commands","peak_requested_nm","terminal_error_m")},
                rows=rows,selected_ticks=selected,placement_release=release,posture_transition=None,contact=None)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
