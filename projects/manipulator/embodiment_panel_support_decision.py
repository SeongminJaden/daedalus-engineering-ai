"""Require complete performance on two distinct synthetic task groups for a common design and method."""
import argparse
import hashlib
import json
from pathlib import Path

SUPPORT_SHA = "f643b3335b837d8a9eee26d48ebd6c87e134732980f79489aefd082d58c82cb7"
PANEL_SHA = "305378fe3b65bd2298acfd7076b863da3270dc847ddf6a6d3967dbd546c351c7"
LIMITS = dict(terminal_error_m=.001, stress_pa=100000., displacement_m=.5e-6)


def load(path, expected):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Unexpected source report hash")
    return json.loads(raw)


def target(group, goal, row, results, cap):
    run = None if results is None else next(r for r in results if r["cap_nm"] == cap)
    values = None
    if run and run["completed"]:
        values = dict(terminal_error_m=run["terminal_error_m"],
                      **{k: run["peaks"][k][k] for k in ("stress_pa", "displacement_m")})
    return dict(group=group, goal_m=goal, source_row_id=row["source_row_id"],
                request_sha256=row["request_sha256"], source_status=row["source_status"],
                status="unassessed" if values is None else "pass" if all(
                    v <= LIMITS[k] for k,v in values.items()) else "fail", metrics=values,
                stop=run["stop"] if run else None)


def frontier(candidates):
    feasible = [c for c in candidates if c["status"] == "pass"]
    def dominates(a, b):
        av, bv = a["worst"], b["worst"]
        return all(av[k] <= bv[k] for k in LIMITS) and any(av[k] < bv[k] for k in LIMITS)
    return [c["id"] for c in feasible if not any(dominates(other,c) for other in feasible)]


def decide(support, panel):
    sl, pl = support["lineage"], panel["lineage"]
    if (sl["source_sha256"] != panel["source_sha256"] or sl["policy_sha256"] != pl["policy_source_sha256"]
            or any(sl[k] != pl[k] for k in ("checkpoint_sha256", "adapter_sha256", "split"))):
        raise ValueError("Task reports disagree on reference or policy lineage")
    index = {(o["design"],o["method"]):o for o in panel["options"]}
    decisions = []
    for cap in (4., 3.):
        candidates = []
        for row in support["cases"]:
            design, method = row["design"], row["method"]
            option = index[design,method]
            if row["design_sha256"] != option["design_sha256"]:
                raise ValueError("Different design across tasks")
            goals = [target("support_long_anchor_station_0",sl["goal_m"],row,row["results"],cap)]
            if [c["index"] for c in option["cases"]] != [0,1]:
                raise ValueError("Unexpected panel corner roster")
            for corner in option["cases"]:
                results = [r["beam"] for r in corner["runs"]] if corner["runs"] is not None else None
                goals.append(target("authored_panel",corner["goal_m"],corner,results,cap))
            complete = all(g["metrics"] is not None for g in goals)
            status = ("unassessed" if not complete else
                      "pass" if all(g["status"] == "pass" for g in goals) else "fail")
            candidates.append(dict(id=f"{design}/{method}", design=design, method=method,
                design_sha256=row["design_sha256"], goals=goals, status=status,
                assessed_count=sum(g["metrics"] is not None for g in goals),
                pass_count=sum(g["status"] == "pass" for g in goals),
                worst={k:max(g["metrics"][k] for g in goals) for k in LIMITS} if complete else None))
        decisions.append(dict(cap_nm=cap,candidates=candidates,nondominated=frontier(candidates)))
    return dict(schema="daedalus.panel_support_decision.v1", support_sha256=SUPPORT_SHA, panel_sha256=PANEL_SHA,
                panel_task_sha256=panel["task_sha256"], policy_lineage=pl, limits=LIMITS,
                required_passes=dict(authored_panel=2,support_long_anchor_station_0=1), decisions=decisions)


def study(support_path,panel_path):
    return decide(load(support_path,SUPPORT_SHA),load(panel_path,PANEL_SHA))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("support_report")
    parser.add_argument("panel_report")
    args=parser.parse_args()
    print(json.dumps(study(args.support_report,args.panel_report),sort_keys=True,indent=2,allow_nan=False))
