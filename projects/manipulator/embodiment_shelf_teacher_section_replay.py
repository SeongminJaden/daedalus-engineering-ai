"""Matched-start closed-loop second shelf leg for the single inward-wall candidate."""
import json
from . import embodiment_shelf_teacher_section_screen as screen

SHA = "e5b3c54af72d79df17994d489b86eb06a554647e28e53e1f26e44e75080d3119"
ARCHIVE = screen.ARCHIVE.with_name("embodiment-shelf-teacher-section-replay-v1.json")


def audit():
    pin = screen.prior.source.pinned
    evidence = pin(screen.ARCHIVE,SHA)
    donor = pin(screen.source.ARCHIVE,screen.SHA)
    site = donor["second"]
    archived = site["run"]
    state = donor["hold"]["trace"][-1]
    if (evidence["sources"][screen.source.ARCHIVE.name]!=screen.SHA or evidence["source_trace_sha256"]!=archived["trace_sha256"]
        or evidence["task"]!=donor["task"] or site["command_source"]!="deterministic_gain_one_teacher"
        or site["decision"]["command_m"] is not None or site["command_m"]!=site["goal_m"]
        or not donor["released"] or evidence["limits"]!=donor["limits"] or donor["limits"]!=screen.prior.LIMITS
        or (donor["control_hz"],donor["plant_hz"],donor["kp"],donor["kd"],donor["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Invalid movement, controller or teacher source")
    short = screen.prior.source.bc._changed_forearm_length(screen.prior.source.bc.build_arm(),-.02)
    results = {}
    for gauge in (3.5,4.0):
        arm = screen.sections.wall.section_arm(short,(40,80,gauge))
        props = screen.sections.wall.properties(arm)
        if props!=evidence["cases"][str(gauge)]["properties"]:
            raise ValueError("Design or inertia mismatch")
        measure = screen.physics.schedule.stock_evaluator(arm)
        run = screen.source.retime.supervisor.settled.phase(arm,measure,state,site["ik"]["retarget_q_rad"],site["goal_m"],
                                                           donor["limits"],archived["start_tick"])
        if gauge==3.5 and run!=archived:
            raise ValueError("Baseline trace, beam, CAD or endpoint parity failure")
        if run["references_sha256"]!=archived["references_sha256"] or run["deadline_s"]!=archived["deadline_s"]:
            raise ValueError("Unequal schedule or reference")
        results[str(gauge)]=dict(properties=props,run=run,leg_pass=all(v is True for v in run["checks"].values()))
    return dict(schema="daedalus.shelf_teacher_section_replay.v1",sources={screen.ARCHIVE.name:SHA,screen.source.ARCHIVE.name:screen.SHA},
                cases=results,task=donor["task"],site=site["site"],goal_m=site["goal_m"],request=site["request"],
                decision=site["decision"],command_source=site["command_source"],command_m=site["command_m"],ik=site["ik"],
                initial_state=state,revised_prior_route=None,**{k:donor[k] for k in (
                "adapted_sha256","teacher_content_sha256","limits","payload_kg","control_hz","plant_hz","kp","kd")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
