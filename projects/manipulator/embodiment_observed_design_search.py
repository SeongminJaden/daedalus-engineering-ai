"""Exact-match search over archived policy requests and physically assessed executions."""
import math
from . import embodiment_indicator_plunger_coverage as sources

choice = sources.choice
SOCKET = ("embodiment-socket-registration-v1.json","687fb973a8575d8441e9bf6d513b2a9c98f6d750d9ece660e1cfd0a42f92d9cf")


def inventory(root=choice.ROOT):
    rows, _ = sources.evidence(root)
    doc = sources.read(root,SOCKET)
    p = doc["registration"]["body"]
    if choice.digest(p)!=doc["registration"]["sha256"]:
        raise ValueError("Invalid socket registration")
    data = choice.sources(root)
    catalog = []
    controls = []
    for section,start,result in zip(("3.60","3.66"),p["starts"],doc["rows"],strict=True):
        row=rows[section]
        y=row["outcome"]
        if (start!=result["start"] or start["identity"]!=y["actual_identity"] or
                start["release_sha256"]!=y["release_sha256"] or result["assessment"]["goal_m"]!=p["selected_goal_m"]):
            raise ValueError("Unpaired socket evidence")
        raw=data[row["execution_source"]["archive"]]
        task=raw["task"] if section=="3.66" else raw["result"]
        key=dict(start=start,model_sha256=p["model_sha256"],payload_kg=p["payload_kg"],rates_hz=p["rates_hz"])
        catalog.append(dict(key=key,goal_m=p["selected_goal_m"],ticks=p["ticks"],action=result["action"],
                            physics=None,source=SOCKET[1]))
        if result["action"]["status"]!="abstained" or any(result[k] is not None for k in ("ik","forecast","run")):
            raise ValueError("Socket record changed")
        registration=raw["task_protocol"] if "task_protocol" in raw else data[next(k for k in data if "load-retiming" in k)]["receipt"]
        if (registration["model_sha256"]!=p["model_sha256"] or registration["payload_kg"]!=p["payload_kg"] or
                registration["limits"]!=p["limits"] or registration["caps"]!=p["caps"]):
            raise ValueError("Different controller protocol")
        catalog.append(dict(key=key,goal_m=task["assessment"]["goal_m"],ticks=row["design_input"]["task_ticks"],
                            action=task["action"],physics=dict(gates=y["original_gates"],metrics=y["metrics"],
                            trace_sha256=y["trace_sha256"]),source=row["execution_source"]["sha256"]))
        controls.append(key)
    return catalog,controls


def search(catalog, candidates, goal, ticks, caps):
    """Candidates identify a release, model, load and rates. Tick budgets are exact per candidate."""
    if (len(goal)!=3 or any(not math.isfinite(v) for v in goal) or set(caps)!=set(choice.CAPS) or
            any(not math.isfinite(v) or v<=0 for v in caps.values()) or
            len({choice.digest(k) for k in candidates})!=len(candidates)):
        raise ValueError("Invalid search request")
    rows=[]
    for key,n in zip(candidates,ticks,strict=True):
        if type(n) is not int or n<=0:
            raise ValueError("Invalid schedule")
        matches=[r for r in catalog if r["key"]==key and r["goal_m"]==goal]
        action=matches[0]["action"] if matches else None
        exact=[r for r in matches if r["ticks"]==n]
        if len(exact)>1 or any(r["action"]!=action for r in matches):
            raise ValueError("Conflicting evidence")
        physics=exact[0]["physics"] if exact else None
        margin=action["margin_m"] if action else None
        if action is None:
            status,missing="unknown_query",["policy_query","ik","forecast","execution"]
        elif action["status"]=="abstained":
            if physics is not None or action["command_m"] is not None:
                raise ValueError("Physical evidence attributed to abstention")
            status,missing="abstained",["ik","forecast","execution"]
        elif action["status"]!="issued" or action["command_m"] is None:
            raise ValueError("Invalid command status")
        elif physics is None:
            status,missing="unknown_execution",["matching_schedule_execution"]
        elif (physics.get("gates") is None or not physics.get("trace_sha256") or
              any(type(physics.get("metrics",{}).get(k)) not in (int,float) or
                  not math.isfinite(physics["metrics"][k]) for k in caps)):
            status,missing="unknown_execution",["complete_gates_metrics_and_trace"]
        else:
            status="feasible" if physics["gates"] is True and all(physics["metrics"][k]<=v for k,v in caps.items()) else "failed"
            missing=[]
        rows.append(dict(key=key,ticks=n,status=status,missing=missing,support_margin_m=margin,
                         physics=physics,source_sha256=sorted({r["source"] for r in matches})))
    eligible=[r for r in rows if r["status"]=="feasible"]
    winner=min(eligible,key=lambda r:(r["key"]["start"]["identity"]["mass_kg"],r["ticks"],choice.digest(r["key"]))) if eligible else None
    order={"unknown_execution":0,"abstained":1,"unknown_query":2}
    diagnostics=sorted((r for r in rows if r["status"] in order),key=lambda r:(
        order[r["status"]],r["support_margin_m"] if r["support_margin_m"] is not None else math.inf,choice.digest(r["key"])))
    return dict(goal_m=goal,caps=caps,rows=rows,selected=winner["key"] if winner else None,
                diagnostic_order=[r["key"]["start"]["identity"]["arm_sha256"] for r in diagnostics])


def audit():
    catalog,keys=inventory()
    socket,indicator=catalog[0]["goal_m"],catalog[1]["goal_m"]
    return dict(schema="daedalus.observed_design_search.v1",sources=dict((SOCKET,sources.DATA)),
                socket=search(catalog,keys,socket,[64,64],choice.CAPS),
                indicator_control=search(catalog,keys,indicator,[64,48],choice.CAPS),
                common_clock_control=search(catalog,keys,indicator,[64,64],choice.CAPS),
                scope="Archived synthetic outcomes. Support margin in metres is the recorded policy gate value. Diagnostic order is for evidence collection only.")


if __name__=="__main__":
    print(choice.encoded(audit()),end="")
