"""Distinguish mandatory route continuity from two separately initialized jobs."""
from . import embodiment_stratified_design_choice as strat

prior,io=strat.prior,strat.io
ROUTE=("embodiment-high-to-lattice-v1.json","b9a9f82652072fc89fbdaef14093f60480c60e169233eda3451c25eca5b210bc")
TASKS={"prefix":("height_95",),"separate_jobs":("height_95","lattice"),"continuous_route":("height_95","sequential_lattice")}


def join(data,route,source):
    protocol=route["protocol"]
    c=source["cases"]["95"]
    if (strat.digest(protocol)!=route["protocol_sha256"] or protocol["first_leg_registration_sha256"]!=c["registration"]["sha256"]
            or protocol["rates_hz"]!=[32,256] or protocol["ticks"]!=[64,64] or protocol["payload_kg"]!=.15
            or protocol["goals_m"]!=[c["registration"]["body"]["selected_goal_m"],[.475,.220,.020]]
            or data["models"]!=dict(frozen=protocol["model_sha256"],combined=protocol["combined_model_sha256"])):
        raise ValueError("Unmatched route protocol")
    for design in data["designs"].values():
        start=dict(identity=design["identity"],release_sha256=design["release_sha256"])
        row,=[v for v in route["rows"] if v["start"]==start]
        baseline,=[v for v in c["rows"] if v["start"]==start]
        for label,model in data["models"].items():
            cells=design["policies"][model]
            b=row["branches"].get(label)
            if b is None:
                continue
            first=cells["height_95"]
            if b["first"]!=first:
                raise ValueError("Different first-leg evidence")
            state=None
            if first["passed"] is True:
                run=baseline["executions"][baseline["policies"][label]["execution"]]["run"]
                if strat.digest(run["trace"])!=first["trace"]:
                    raise ValueError("Invalid first trace")
                state={k:run["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
            if b["state"]!=state or (state is None and b["second_status"]!="blocked_predecessor"):
                raise ValueError("Invalid second-leg handoff")
            status=b["second_status"]
            if (b["execution"] is not None or b["second_physical_passed"] is not None or b["route_passed"]
                    or status not in ("blocked_predecessor","abstained")
                    or (status=="abstained" and (b["action"]["command_m"] is not None or b["action"]["status"]!="abstained"))):
                raise ValueError("Suffix evidence differs from registered blocked or abstained result")
            cells["sequential_lattice"]=dict(status=status,passed=None,trace=None,measured=None,
                 predecessor_trace=first["trace"],handoff_sha256=strat.digest(state) if state is not None else None,
                 branch=None,support_violation_m=(b["action"] or {}).get("margin_m"))
    return data


def decide(data,model,horizon,caps):
    """Task deadline applies to each motion. No time budget for a reset transition is implied."""
    tasks=TASKS[horizon]
    result=prior.choose(data,model,caps,tasks)
    for wall,score in result["designs"].items():
        required=score["tasks"]
        known_stop=any(r["source_status"] in ("abstained","blocked_predecessor","forecast_withheld","physical_failure")
                       for r in required.values())
        score["completion_status"]=("not_completed" if known_stop else "completed" if
            all(r["trace"] and data["designs"][wall]["policies"][model][task]["passed"] is True
                for task,r in required.items()) else "unknown")
        score["observed_motion_s"]=sum(data["designs"][wall]["policies"][model][task]["measured"]["deadline_s"]
                                     for task,r in required.items() if r["trace"])
        score["full_required_motion_s"]=score["observed_motion_s"] if score["completion_status"]=="completed" else None
    return result


def audit(root=io.choice.ROOT):
    evidence=prior.inventory(root)
    src=io.read(root,strat.STRATA)
    strat.augment(evidence,src,{w:io.read(root,ref) for w,ref in prior.RELEASES.items()})
    join(evidence,io.read(root,ROUTE),src)
    decisions={}
    for k,caps in (("registered",prior.CAPS),("91kPa",dict(prior.CAPS,stress_pa=91000.))):
        decisions[k]={h:{label:decide(evidence,model,h,caps) for label,model in evidence["models"].items()} for h in TASKS}
    return dict(schema="daedalus.route_horizon_design_choice.v1",sources=dict((ROUTE,strat.STRATA,*prior.SOURCES.values(),*prior.RELEASES.values())),
                models=evidence["models"],decisions=decisions,
                handoffs={w:{label:d["policies"][model].get("sequential_lattice") for label,model in evidence["models"].items()}
                          for w,d in evidence["designs"].items()},
                scope="Two fixed reused synthetic goals at 150 g. A standalone lattice trace starts from commissioning; "
                      "the sequential suffix requires the achieved 95 mm endpoint. Separate-job time sums observed motions "
                      "only; reset cost is unmeasured. Completion and compliance with caller caps are scored separately.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
