"""One fixed second-leg-only timing change after the verified shelf handoff."""
import json
import numpy as np
from . import embodiment_site_fold_shelf_handoff as handoff

SOURCE=handoff.ARCHIVE
SHA="860bd00e43f9a467d975ec1ca7ae054fb57c1f8f49d1b5b81180dd8e7104a964"
ARCHIVE=SOURCE.with_name("embodiment-shelf-second-retime-v1.json")
PERIODS=(54,90)


def audit():
    short=handoff.first.timing.prior.via.direct.postures.sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    history=pin(SOURCE,SHA)
    first=pin(handoff.SOURCE,handoff.SHA)
    direct,fold=history["rows"]
    old_terminal=first["runs"][1]["run"]["trace"][-1]
    arm,*_=short.sources()
    if (history["source_sha256"]!=handoff.SHA or direct["status"]!="blocked_by_first_site" or direct["run"] is not None
        or not fold["first_pass"] or fold["passes"] or history["periods"]!=[36,60] or history["absolute_deadlines_s"]!=[3.,6.]
        or history["design_sha256"]!=loaded.digest(arm.model_dump(mode="json")) or history["payload_kg"]!=loaded.MASS
        or old_terminal["q_rad"]!=fold["handoff_q_rad"] or old_terminal["qd_rad_s"]!=fold["handoff_qd_rad_s"]
        or old_terminal["reference_q_rad"]!=fold["knots"][0]):
        raise ValueError("Invalid source branch, physical state, load or reference")
    refs=[dict(time_s=i/32,reference_q_rad=loaded.reference(fold["knots"],PERIODS,i)[0].tolist())
          for i in range(sum(PERIODS)+1)]
    previous=fold["run"]["trace"]
    if any(row["reference_q_rad"]!=previous[2*i//3]["reference_q_rad"] for i,row in enumerate(refs) if i%3==0):
        raise ValueError("Shared normalized reference samples differ")
    run,beam=loaded.phase(arm,np.array(fold["handoff_q_rad"]),np.array(fold["handoff_qd_rad_s"]),fold["knots"],
                          PERIODS,history["goals_m"][1],refs,history["limits"])
    trace=run["trace"]
    measure=short.schedule.stock_evaluator(arm)
    stock=[measure(s) for s in trace]
    bad=[dict(tick=s["hold_tick"],pairs=[p for p in s["pairs"] if p["status"]!="positive_gap"])
         for s in stock if any(p["status"]!="positive_gap" for p in s["pairs"])]
    near=min(((p["distance_mm"],s["hold_tick"],p) for s in stock for p in s["pairs"]),key=lambda item:item[0])
    clear=not bad and all(len(s["pairs"])==10 for s in stock)
    checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                sampled_stock_clear=clear if run["completed"] or not clear else None)
    stress=beam["peaks"]["stress_pa"]
    index=stress["tick"]
    command_index=index-int(stress["side"]=="left")
    return dict(schema="daedalus.shelf_second_retime.v1",control_sha256=SHA,first_source_sha256=handoff.SHA,
                **{k:history[k] for k in ("task","split","source_task_id","source_record_id","goals_m","design_sha256",
                                         "payload_kg","controller_hz","plant_hz","kp","kd","limits")},
                direct_branch=dict(status=direct["status"],first_metrics=direct["first_metrics"],second_run=None),
                first_metrics=fold["first_metrics"],knots=fold["knots"],periods=PERIODS,absolute_deadlines_s=[3.,7.5],
                control=dict(absolute_deadlines_s=history["absolute_deadlines_s"],periods=history["periods"],metrics=fold["metrics"],
                             effort=fold["effort"],checks=fold["checks"],passes=fold["passes"]),
                trace_sha256=loaded.digest(trace),reference_sha256=loaded.digest(refs),sample_count=len(trace),
                start=trace[0],at_old_deadline=trace[96] if len(trace)>96 else None,final=trace[-1],stop=run["stop"],
                metrics=short.parent.metrics(run,beam),effort=handoff.first.timing.effort(run),checks=checks,
                sequence_pass=fold["first_pass"] and all(v is True for v in checks.values()),
                stock=dict(count=sum(len(s["pairs"]) for s in stock),digest=loaded.digest(stock),failed=bad,
                           min_gap_mm=near[0],tick=near[1],pair=near[2],state=trace[near[1]]),
                stress_witness=dict(state=trace[index],applied_nm=trace[command_index]["command"]["applied_nm"]))


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
