"""Retrospective all-corner comparison of two controller schedules on the four-hole plate."""
from collections import Counter
import json

from . import embodiment_bayonet_wall_commission_retime as prep
from . import embodiment_four_hole_plate as plate

source=plate.source
SHA="43c80acb7231fb15edb35d36d859ed1e7722429b4a9b203ad747ad2fe3b996f3"
ARCHIVE=plate.ARCHIVE.with_name("embodiment-four-hole-timing-v1.json")
SPEC=dict(split="retrospective_development",schedules_ticks=[16,24],required_cases=8,
          selection="shortest duration passing all eight cases for each fixed policy",independent_validation=None)
COMMISSIONING_DIAGNOSTICS={"terminal_joint","terminal_speed"}


def choose(totals):
    return next((t for t in SPEC["schedules_ticks"] if totals[str(t)]=={"passed":SPEC["required_cases"]}),None)


def audit():
    pin=source.radial.previous.pinned
    old=pin(plate.ARCHIVE,SHA)
    dev=pin(plate.panel.ARCHIVE,plate.previous.SHA)
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    limits=old["limits"]
    if old["denominator_per_policy"]!=8 or protocol["limits"]!=limits:
        raise ValueError("Changed roster or limits")
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,3.5))
    design=source.transfer.wall.properties(arm)["design_sha256"]
    measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    data={}
    for origin in plate.SPEC["starts"]:
        identity=dev["cases"][plate.SPEC["drive"]]["identity"]
        family=dev["cases"][plate.SPEC["drive"]]["families"][origin]
        state=plate.achieved_start(family)
        data[origin]={}
        for site,goal in plate.sites().items():
            c=old["cases"][origin][site]
            if (state!=c["start"] or c["request"]["goal_xyz"]!=goal or c["identity"]!=identity
                    or design!=identity["arm_sha256"] or c["approach_trace_sha256"]!=family["legs"][-1]["outcome"]["run"]["trace_sha256"]):
                raise ValueError("Unmatched achieved state, goal or arm")
            modes={}
            runs={}
            for mode,m in c["modes"].items():
                key=m["execution_key"]
                if key is None:
                    if m["status"] not in ("abstained","excluded"):
                        raise ValueError("Unexplained missing command")
                    modes[mode]=dict(command=None,key=None,status={"16":m["status"],"24":m["status"]})
                    continue
                command=m["decision"]["command_m"]
                e=c["executions"][key]
                if source.digest([identity,state,goal,command])!=key or e["decision"]["command_m"]!=command:
                    raise ValueError("Command identity mismatch")
                if key not in runs:
                    control=e["run"]
                    end=e["ik"]["retarget_q_rad"]
                    if (control["trace_sha256"]!=source.digest(control["trace"]) or prep.baseline.parity.state(control["trace"][0])!=state
                            or control["trace"][-1]["reference_q_rad"]!=end):
                        raise ValueError("Invalid archived control")
                    run=prep.movement(arm,measure,state,end,goal,24,identity["inertia_kg_m2"],protocol)
                    if run["checks"].keys()-control["checks"].keys()!=COMMISSIONING_DIAGNOSTICS:
                        raise ValueError("Unexpected additional or missing commissioning diagnostics")
                    gates={k:run["checks"][k] for k in control["checks"]}
                    runs[key]=dict(control_trace_sha256=control["trace_sha256"],control_checks=control["checks"],
                                   control_error_m=control["terminal_error_m"],ik_sha256=source.digest(e["ik"]),
                                   error_at_old_deadline_m=next((s["error_m"] for s in run["trace"] if s["tick"]==16),None),
                                   run=run,gates=gates,status="passed" if all(gates.values()) else "failed")
                modes[mode]=dict(command=command,key=key,status={"16":m["status"],"24":runs[key]["status"]})
            data[origin][site]=dict(modes=modes,runs=runs,request=c["request"],approach_trace_sha256=c["approach_trace_sha256"],
                                    start_sha256=source.digest(state))
    totals={m:{t:dict(Counter(c["modes"][m]["status"][t] for cases in data.values() for c in cases.values()))
               for t in ("16","24")} for m in ("frozen","adapted")}
    if any(totals[m]["16"]!=old["totals"][m] for m in totals):
        raise ValueError("Baseline outcomes differ")
    return dict(schema="daedalus.four_hole_timing.v1",spec=SPEC,source_sha256=SHA,model_sha256=old["model_sha256"],
                training_hashes=old["training_hashes"],exclusion_sha256=old["exclusion_sha256"],limits=limits,
                approach_archive_sha256=plate.previous.SHA,identity=identity,cases=data,totals=totals,
                development_ticks={m:choose(counts) for m,counts in totals.items()})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
