"""Single predeclared first-leg duration change on the matched 125 g TCP replay."""
from itertools import combinations
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_combined_payload as loaded

SOURCE = loaded.SOURCE.with_name("embodiment-detour-combined-payload-v1.json")
SHA = "394838d553040e05a3ac62bcea6a5bdcc21c9fb7a33eec12925b05f483a50b2f"
PERIODS = ((24,36,60),(8,),(20,))


def stock_evaluator(arm):
    cad = loaded.replay.ticks.parent.stock.geometry.cad
    kernel = cad.require_kernel()
    blanks = {}
    for link in arm.links:
        sec = link.genome.section
        blanks[link.name] = cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,
                                           sec.wall_thickness_m,kernel,link_frame=True)
    adjacent = {frozenset((j.parent,j.child)) for j in arm.joints}
    pairs = [(a,b) for a,b in combinations(blanks,2) if frozenset((a,b)) not in adjacent]

    def measure(row):
        frames = forward_kinematics(arm,row["q_rad"]).link_transforms
        bodies = {n:cad._place(body,frames[n],kernel) for n,body in blanks.items()}
        return dict(hold_tick=row["tick"],pairs=[dict(pair=[a,b],**cad.measure(bodies[a],bodies[b])) for a,b in pairs])
    return measure


def audit():
    pinned = loaded.replay.DYNAMICS.paired.bundle.pinned
    base = pinned(SOURCE,SHA)
    source = loaded.combined.source
    targets = pinned(source.SOURCE_PATH,source.SOURCE_SHA)
    first,second = targets["first_reference"],targets["second_reference"]
    arm = loaded.assembly()
    if (loaded.digest(arm.model_dump(mode="json"))!=base["design_sha256"] or
        loaded.digest([first,second])!=base["reference_sha256"] or targets["policy_sha256"]!=base["policy_sha256"] or
        base["payload_kg"]!=loaded.MASS or base["periods"]!=[[20,30,50],[8],[20]]):
        raise ValueError("Design, payload, original timing or frozen reference mismatch")
    measure = stock_evaluator(arm)
    start = base["stages"][0]["run"]["trace"][0]
    q,v = map(np.array,(start["q_rad"],start["qd_rad_s"]))
    stages, states = [], {}
    release = None
    total_ticks = 0
    for i,(name,knots) in enumerate(zip(("first","hold","second"),(first,[first[-1]],second))):
        periods = PERIODS[i]
        baseline = base["stages"][i]["run"]["trace"]
        reference = baseline if i else [dict(reference_q_rad=loaded.reference(knots,periods,k)[0].tolist(),time_s=k/32)
                                        for k in range(sum(periods)+1)]
        goal = base["goals_m"][int(i==2)]
        run,beam = loaded.phase(arm,q,v,knots,periods,goal,reference,base["protocol"])
        stock = [measure(r) for r in run["trace"]]
        for row in run["trace"]:
            states[total_ticks+row["tick"]] = row["q_rad"]
        stages.append(dict(stage=name,start_s=total_ticks/32,run=run,beam=beam,stock=stock,
                           metrics=loaded.parent.metrics(run,beam)))
        total_ticks += sum(periods)
        if not run["completed"]:
            break
        last = run["trace"][-1]
        q,v = map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if name=="hold":
            release = loaded.parent.release.release_checks(dict(run=run,beam=beam,stock=stock,protocol=base["protocol"],hold_ticks=8))
            if not all(release.values()):
                break
    eligible = (len(stages)==3 and stages[-1]["run"]["goal_pass"] is True and all(
        s["run"]["completed"] and s["metrics"]["clips"]==0 and
        all(s["beam"]["checks"][k] is True for k in ("stress_pa","displacement_m")) and
        all(p["status"]=="positive_gap" for t in s["stock"] for p in t["pairs"]) for s in stages))
    old = []
    for i,t in enumerate(base["deadlines_s"]):
        q_old = states.get(round(t*32))
        error = math.dist(forward_kinematics(arm,q_old).tool_position(),base["goals_m"][int(i==2)]) if q_old is not None else None
        old.append(dict(time_s=t,goal_index=int(i==2),error_m=error))
    return dict(schema="daedalus.detour_loaded_retime.v1",source_sha256=SHA,reference_source_sha256=source.SOURCE_SHA,
                **{k:base[k] for k in ("design_sha256","reference_sha256","policy_sha256","payload_kg","tcp_offset_m","goals_m","protocol")},
                periods=PERIODS,deadlines_s=[3.75,4.,4.625],old_deadline_observations=old,stages=stages,release_checks=release,
                old_eligible=base["route_eligible"],old_metrics=[s["metrics"] for s in base["stages"]],
                second_leg_status="executed" if len(stages)==3 else "blocked",route_eligible=eligible)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
