"""Compare two observed placement-02 design and schedule combinations, retaining blocked goals."""
import argparse
import hashlib
import json
import math

from . import embodiment_radial_vertical_wall_entry_decision as entry

PINS = {
    "placement-two":"71ddc80a32b15a92ebbd006161eec79a5d4758eebafe8573c90e7792d1bcff5d",
    "placement-two-second-leg":"6a2a055c808e3d8f3af564777e574ab2cefbf32520551b96cabd2b0ea3c889f3",
    "placement-two-third-retiming":"cb4f14bec61680625db02e217657e6c3f6e8f51727de652caddc86d801bcd42d",
    "wall-prefix":"0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a",
    "wall-fourth-hold":"26bda5236ef1e6e25a9704b25d48d641d07171ac416ead260ea8bdecdb746f52",
    "wall-after-hold":"c64bf5b841d760379eaa7b165c14f86fa5810671d7c56ef1a3ec831e0e35f6e7",
}
STATE = ("q_rad","qd_rad_s","reference_q_rad")


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def summarize(legs, start, goals, blocked, deadline_s):
    rows = []
    state = start
    ticks = 0
    for i,(src,run,periods) in enumerate(legs):
        trace = run["trace"]
        refs = [dict(time_s=r["time_s"],reference_q_rad=r["reference_q_rad"]) for r in trace]
        decision = src["decision"]
        if (rows and rows[-1]["status"]!="passed" or any(trace[0][k]!=state[k] for k in STATE)
                or digest(trace)!=run["trace_sha256"] or digest(refs)!=run["references_sha256"]
                or [r["tick"] for r in trace]!=list(range(sum(periods)+1))
                or any(r["time_s"]!=r["tick"]/32 for r in trace)
                or src["request"]["goal_xyz"]!=goals[i] or decision["status"]!="issued"
                or decision["command_m"]!=goals[i] or set(run["checks"])!=entry.GATES
                or any(type(v) is not bool for v in run["checks"].values())
                or run["passes"]!=all(run["checks"].values())):
            raise ValueError("Route evidence, clock, reference, gate or handoff mismatch")
        ticks += sum(periods)
        state = trace[-1]
        rows.append(dict(site=i+1,goal_m=goals[i],command_m=decision["command_m"],request_sha256=digest(src["request"]),
                         periods_ticks=periods,deadline_s=ticks/32,references_sha256=run["references_sha256"],
                         trace_sha256=run["trace_sha256"],status="passed" if run["passes"] else "failed",
                         checks=run["checks"],error_m=state["task_error_m"],peak_applied_nm=run["peak_applied_nm"],
                         peak_stress_pa=run["metrics"]["peaks"]["stress_pa"]["stress_pa"]))
    for item in blocked:
        if item["status"]!="blocked_by_predecessor" or item["goal_m"]!=goals[len(rows)] or rows[-1]["status"]=="passed":
            raise ValueError("Unsupported blocked successor")
        rows.append(dict(site=len(rows)+1,goal_m=item["goal_m"],status="blocked",command_m=None,periods_ticks=None,
                         trace_sha256=None,checks=None,deadline_s=None,error_m=None,peak_stress_pa=None,peak_applied_nm=None))
    if len(rows)!=len(goals):
        raise ValueError("Incomplete route roster")
    complete = all(r["status"]=="passed" for r in rows)
    return dict(rows=rows,all_six_passed=complete,observed_until_s=ticks/32,successful_completion_s=ticks/32 if complete else None,
                decision=("route_failed" if not complete else "deadline_unassessed" if deadline_s is None else
                          "deadline_missed" if ticks/32>deadline_s else "eligible"),
                eligible=complete and deadline_s is not None and ticks/32<=deadline_s)


def audit(deadline_s=None):
    if deadline_s is not None and not entry.numeric(deadline_s):
        raise ValueError("Invalid deadline")
    loaded = {}
    for name,sha in PINS.items():
        raw = entry.SOURCE.with_name(f"embodiment-radial-vertical-{name}-v1.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError("Route archive digest mismatch")
        loaded[name]=json.loads(raw)
    first,second,third,prefix,hold,final = (loaded[k] for k in PINS)
    start = first["prescribed_start"]
    common = ("task","model_sha256","limits","control_hz","plant_hz","kp","kd","payload_kg","achieved_commissioning")
    if (any(s[k]!=first[k] for k in common for s in loaded.values())
            or any(s["prescribed_start"]!=start for s in (second,third,prefix))
            or any(s["design_sha256"]!=prefix["baseline_design_sha256"] for s in (first,second,third))
            or any(s["properties"]!=prefix["properties"] for s in (hold,final))
            or final["fourth_trace_sha256"]!=hold["trace_sha256"]):
        raise ValueError("Unpaired task, design, protocol or prescribed start")
    goals = [first["goal_m"],*[s["goal_m"] for s in first["successors"]]]
    if len(goals)!=6 or len(prefix["rows"])!=3 or len(final["rows"])!=2:
        raise ValueError("Unexpected route roster")
    thin = [(first,first["result"]["run"],[40]),(second,second["result"]["run"],[40]),(third,third["run"],[48])]
    thick = [(r,r["run"],[r["ticks"]]) for r in prefix["rows"]] + [(hold,hold,hold["periods_ticks"])] + [
        (r,r["run"],[r["ticks"]]) for r in final["rows"]]
    cases = {"3.5":summarize(thin,start,goals,third["successors"],deadline_s),
             "4.0":summarize(thick,start,goals,[],deadline_s)}
    pairing = []
    for a,b in zip(cases["3.5"]["rows"],cases["4.0"]["rows"]):
        observed = a["status"]!="blocked" and b["status"]!="blocked"
        pairing.append(dict(site=a["site"],both_executed=observed, same_command=(a["command_m"]==b["command_m"]) if observed else None,
                            same_clock=(a["periods_ticks"]==b["periods_ticks"]) if observed else None,
                            same_joint_reference=(a["references_sha256"]==b["references_sha256"]) if observed else None))
    return dict(schema="daedalus.vertical_wall_route_choice.v1",sources=PINS,**{k:first[k] for k in common},
                prescribed_start_sha256=digest(start),designs={"3.5":first["design_sha256"],"4.0":prefix["properties"]["design_sha256"]},
                deadline_s=deadline_s,candidates=cases,pairing=pairing,eligible_wall_mm=[w for w,r in cases.items() if r["eligible"]],
                scope="Two observed wall and schedule combinations, one reused synthetic placement, prescribed initial rest")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deadline-s",type=float)
    print(json.dumps(audit(**vars(parser.parse_args())),sort_keys=True,separators=(",",":"),allow_nan=False))
