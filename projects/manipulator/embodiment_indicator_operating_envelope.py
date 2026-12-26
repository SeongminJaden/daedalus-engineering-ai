"""Choose one unchanged design and exact schedule across caller-specified operating limits."""
import math
from . import embodiment_observed_design_search as observed

choice = observed.choice
PARENT = ("embodiment-observed-design-search-v1.json","e34aa7fee51901d9a7775e86deb7e4aa277138f09a3a543b245bdd2ab463d9ec")
LIMITS = dict(choice.CAPS,deadline_s=2.0)


def decide(catalog,keys,goal,scenarios):
    if not scenarios or any(set(s)!=set(LIMITS) or any(type(v) not in (float,int) or
            not math.isfinite(v) or v<=0 for v in s.values()) for s in scenarios.values()):
        raise ValueError("Expected complete positive finite limits for each operating scenario")
    options = []
    for key in keys:
        ident = key["start"]["identity"]
        for ticks in (48,64):
            by_scenario = {}
            for name,limits in scenarios.items():
                caps = {k:limits[k] for k in choice.CAPS}
                row, = observed.search(catalog,[key],goal,[ticks],caps)["rows"]
                margins = dict.fromkeys(limits)
                margins.update(deadline_s=limits["deadline_s"]-ticks/key["rates_hz"][0],
                               mass_kg=limits["mass_kg"]-ident["mass_kg"])
                if row["physics"] is not None:
                    metrics = row["physics"]["metrics"]
                    if metrics["task_s"] != ticks/key["rates_hz"][0] or metrics["mass_kg"] != ident["mass_kg"]:
                        raise ValueError("Conflicting schedule or assembly")
                    for k in caps:
                        value=metrics.get(k)
                        if type(value) in (int,float) and math.isfinite(value):
                            margins[k]=limits[k]-value
                violated = [k for k,v in margins.items() if v is not None and v<0]
                status=row["status"]
                if violated or status in ("failed","abstained"):
                    qualification="ineligible"
                elif status=="feasible":
                    qualification="eligible"
                else:
                    qualification="unknown"
                by_scenario[name]=dict(qualification=qualification,execution_status=status,margins=margins,
                                       violated=violated,missing=row["missing"])
            statuses={r["qualification"] for r in by_scenario.values()}
            robust="ineligible" if "ineligible" in statuses else "unknown" if "unknown" in statuses else "eligible"
            options.append(dict(id=choice.digest([key,ticks]),key=key,ticks=ticks,conditions=by_scenario,
                                status=robust,trace_sha256=(row["physics"] or {}).get("trace_sha256"),
                                request_sources=row["source_sha256"]))
    ordered=sorted(options,key=lambda r:(r["key"]["start"]["identity"]["mass_kg"],r["ticks"],r["id"]))
    selected=next((r for r in ordered if r["status"]=="eligible"),None)
    unresolved=[]
    for r in ordered:
        if r is selected:
            break
        if r["status"]=="unknown":
            unresolved.append(r["id"])
    return dict(scenarios=scenarios,options=options,selected=selected["id"] if selected else None,
                unresolved_preferred_options=unresolved,
                conclusion=("best_observed" if unresolved else "best_on_grid") if selected else
                           ("unresolved" if unresolved else "no_feasible_option"))


def audit():
    old=observed.sources.read(choice.ROOT,PARENT)
    catalog,keys=observed.inventory()
    goal=old["indicator_control"]["goal_m"]
    if observed.search(catalog,keys,goal,[64,48],choice.CAPS)!=old["indicator_control"]:
        raise ValueError("Indicator executions do not reproduce prior decision")
    contexts=dict(standard=LIMITS,stress_reserve=dict(LIMITS,stress_pa=91700.),
                  fast=dict(LIMITS,deadline_s=1.75),torque_reserve=dict(LIMITS,requested_nm=3.57))
    suites=dict(standard=["standard"],stress_and_fast=["standard","stress_reserve","fast"],
                opposing_reserves=["stress_reserve","torque_reserve"])
    return dict(schema="daedalus.indicator_operating_envelope.v1",source=dict([PARENT,observed.sources.DATA]),
                goal_m=goal,scope="150 g archived synthetic indicator. Task deadline excludes commissioning. "
                "Torque and stress include commissioning. Budget scenarios reuse the same executions.",
                objective="Minimum mass then shortest exact schedule among candidates satisfying every required scenario.",
                studies={name:decide(catalog,keys,goal,{k:contexts[k] for k in labels}) for name,labels in suites.items()})


if __name__=="__main__":
    print(choice.encoded(audit()),end="")
