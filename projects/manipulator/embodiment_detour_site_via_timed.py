"""Two-second matched feedback trial of the short-arm one-radian wrist fold."""
import json
import numpy as np
from . import embodiment_detour_site_via as via

SOURCE=via.ARCHIVE
SHA="72b609b0ae042c02dc033b17d1cdb9eea19f2192ce9f42e43cb270c95faa6301"
ARCHIVE=SOURCE.with_name("embodiment-detour-site-via-timed-v1.json")
PERIODS=(24,40)


def audit():
    short=via.direct.postures.sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    src=pin(SOURCE,SHA)
    direct=pin(via.SOURCE,via.SHA)
    base,=[d for d in direct["designs"] if d["design"]=="short"]
    folded,=[c for c in src["cases"] if c["name"]=="wrist_fold_one"]
    episode=pin(short.gravity.SOURCE.with_name("embodiment-detour-short-loaded-v1.json"),base["episode_source_sha256"])
    start=episode["stages"][0]["run"]["trace"][0]
    arm,*_=short.sources()
    if (src["source_sha256"]!=via.SHA or src["design_sha256"]!=loaded.digest(arm.model_dump(mode="json"))
        or src["design_sha256"]!=episode["design_sha256"] or src["payload_kg"]!=episode["payload_kg"] or
        src["payload_kg"]!=loaded.MASS or src["limits"]!=episode["limits"]
        or any(src[k]!=base[k] for k in ("start_q_rad","end_q_rad","target_id","goal_m"))
        or src["start_q_rad"]!=start["q_rad"] or start["qd_rad_s"]!=[0.]*6 or src["via_index"]!=12):
        raise ValueError("Design, clock setup, load, reference or starting state mismatch")
    measure=short.schedule.stock_evaluator(arm)
    runs=[]
    for name,mid,static_pass in (("direct",base["samples"][12]["q_rad"],base["all_sampled_checks_pass"]),
                                 ("wrist_fold_one",folded["via_q_rad"],folded["all_sampled_checks_pass"])):
        knots=[src["start_q_rad"],mid,src["end_q_rad"]]
        reference=[dict(time_s=i/32,reference_q_rad=loaded.reference(knots,PERIODS,i)[0].tolist()) for i in range(65)]
        run,beam=loaded.phase(arm,np.asarray(start["q_rad"]),np.asarray(start["qd_rad_s"]),knots,
                              PERIODS,src["goal_m"],reference,src["limits"])
        stock=[measure(row) for row in run["trace"]]
        clear=all(len(t["pairs"])==10 and all(p["status"]=="positive_gap" for p in t["pairs"]) for t in stock)
        checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                    sampled_stock_clear=clear if run["completed"] or not clear else None)
        runs.append(dict(name=name,knots=knots,reference_sha256=loaded.digest(reference),static_pass=static_pass,run=run,
                         beam=beam,stock=stock,checks=checks,passes=all(v is True for v in checks.values()),
                         metrics=short.parent.metrics(run,beam)))
    return dict(schema="daedalus.detour_site_via_timed.v1",source_sha256=SHA,direct_sha256=via.SHA,
                episode_source_sha256=base["episode_source_sha256"],periods=PERIODS,deadline_s=2.,
                controller_hz=32,plant_hz=256,kp=36.,kd=12.,start_qd_rad_s=start["qd_rad_s"],
                **{k:src[k] for k in ("design_sha256","goal_m","target_id","payload_kg","limits")},runs=runs)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
