"""One 4.5 s third shelf leg, with both predecessors and all reference knots frozen."""
import json
import numpy as np
from . import embodiment_shelf_third_handoff as third

SOURCE=third.ARCHIVE
SHA="58a52402d0e1857b63fb6e6f8a0bd119c27a156fc51abbe3c73ba24f983906ee"
ARCHIVE=SOURCE.with_name("embodiment-shelf-third-retime-v1.json")
PERIODS=(54,90)


def audit():
    first=third.second.handoff.first
    short=first.timing.prior.via.direct.postures.sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    control=pin(SOURCE,SHA)
    prev=pin(third.SOURCE,third.SHA)
    arm,*_=short.sources()
    initial=prev["final"]
    old=control["third"]
    if (not third.ready(prev) or control["source_sha256"]!=third.SHA or control["sequence_pass"] or
        control["periods"]!=[36,60] or control["absolute_deadlines_s"]!=[3.,7.5,10.5] or
        control["payload_kg"]!=loaded.MASS or loaded.digest(arm.model_dump(mode="json"))!=control["design_sha256"] or
        any(initial[k]!=old["start"][k] for k in ("q_rad","qd_rad_s","reference_q_rad")) or
        initial["reference_q_rad"]!=control["knots"][0] or control["direct_branch"]["status"]!="blocked_by_first_site"):
        raise ValueError("Control, inherited state, design or clock mismatch")
    knots=control["knots"]
    def reference(periods):
        return [dict(time_s=i/32,reference_q_rad=loaded.reference(knots,periods,i)[0].tolist()) for i in range(sum(periods)+1)]
    orig=reference(control["periods"])
    refs=reference(PERIODS)
    if loaded.digest(orig)!=old["reference_sha256"] or any(refs[i]["reference_q_rad"]!=orig[2*i//3]["reference_q_rad"]
                                                            for i in range(0,len(refs),3)):
        raise ValueError("Reference changed at common normalized ticks")
    goal=control["goals_m"][2]
    run,beam=loaded.phase(arm,np.array(initial["q_rad"]),np.array(initial["qd_rad_s"]),knots,PERIODS,goal,refs,control["limits"])
    trace=run["trace"]
    measure=short.schedule.stock_evaluator(arm)
    stock=[measure(s) for s in trace]
    failures=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    near=min(((p["distance_mm"],s["hold_tick"],p) for s in stock for p in s["pairs"]),key=lambda x:x[0])
    clear=not failures and all(len(t["pairs"])==10 for t in stock)
    checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                sampled_stock_clear=clear if run["completed"] or not clear else None)
    w=beam["peaks"]["stress_pa"]
    return dict(schema="daedalus.shelf_third_retime.v1",control_sha256=SHA,predecessor_sha256=third.SHA,
                **{k:control[k] for k in ("task","split","source_task_id","source_record_id","goals_m","task_sha256",
                                          "design_sha256","payload_kg","limits","kp","kd","controller_hz","plant_hz",
                                          "direct_branch","prior_checkpoint_errors_m","original_second_control_pass","knots")},
                absolute_deadlines_s=[3.,7.5,12.],periods=PERIODS,control=dict(periods=control["periods"],
                absolute_deadlines_s=control["absolute_deadlines_s"],sequence_pass=control["sequence_pass"],
                metrics=old["metrics"],effort=old["effort"],checks=old["checks"],reference_sha256=old["reference_sha256"]),
                start=trace[0],at_old_deadline=trace[96] if len(trace)>96 else None,final=trace[-1],stop=run["stop"],
                sequence_pass=all(x is True for x in checks.values()),checks=checks,metrics=short.parent.metrics(run,beam),
                effort=first.timing.effort(run),trace_sha256=loaded.digest(trace),reference_sha256=loaded.digest(refs),
                stock=dict(count=sum(len(s["pairs"]) for s in stock),digest=loaded.digest(stock),failures=failures,
                           min_gap_mm=near[0],pair=near[2],state=trace[near[1]]),
                stress_witness=dict(state=trace[w["tick"]],applied_nm=trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"]))


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
