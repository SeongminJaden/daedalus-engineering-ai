"""Choose minimum distinct arm variants for multiple stations using paired archived runs."""
import itertools
import math
from . import embodiment_indicator_plunger_coverage as io

RESET=("embodiment-independent-reset-pair-v1.json","f6c1f915fb7add178ed569c113a840ce17c10c004f16b7777969528138134406")
RELAY=("embodiment-relay-cover-transfer-v1.json","5b31c69a97201137b2cde39456426c340f5d4ba6144a9a6f2e67e2d6e9d91ae4")
CAPS=dict(mass_kg=1.2,task_stress_pa=92000.,task_torque_nm=3.70,task_error_m=.001,task_s=2.)


def inventory(root):
    reset,relay=map(lambda ref:io.read(root,ref),(RESET,RELAY))
    p=relay["registration"]["body"]
    r=reset["protocol"]
    if (io.choice.digest(r)!=reset["protocol_sha256"] or io.choice.digest(p)!=relay["registration"]["sha256"]
            or p["sources"].get(RESET[0])!=RESET[1] or p["model_sha256"]!=r["model_sha256"]
            or p["payload_kg"]!=r["load_kg"] or p["rates_hz"]!=r["rates_hz"] or p["ticks"]!=r["ticks"][-1]):
        raise ValueError("Unmatched protocols")
    records={}
    for d,rr in zip(reset["rows"],relay["rows"],strict=True):
        arm=d["identity"]
        if (rr["start"]!=dict(identity=arm,release_sha256=io.choice.digest(d["release"])) or
                any(phase["failures"] for phase in d["phases"].values())):
            raise ValueError("Unmatched commissioning")
        for station,result,goal in (("indicator",d["result"],r["task_goal_m"]),("relay",rr,p["selected_goal_m"])):
            run=result["run"]
            a=result["assessment"]
            if (a["goal_m"]!=goal or a["trace_sha256"]!=io.choice.digest(run["trace"]) or
                    any(run["trace"][0][k]!=v for k,v in d["release"].items())):
                raise ValueError("Unmatched task or execution")
            m=a["metrics"]
            records.setdefault(station,{})[str(d["wall_mm"])]=dict(
                gates=a["allowed"] is True and a["passed"] is True,trace_sha256=a["trace_sha256"],
                arm_sha256=arm["arm_sha256"],release_sha256=d["release_sha256"],
                metrics=dict(mass_kg=arm["mass_kg"],task_stress_pa=m["stress_pa"],task_torque_nm=m["requested_nm"],
                             task_error_m=m["tracking_m"],task_s=run["ticks"]/p["rates_hz"][0]))
    return records


def cover(records,limits,designs,max_variants):
    if (not limits or not designs or len(set(designs))!=len(designs) or type(max_variants)!=int
            or not 1<=max_variants<=len(designs) or any(set(c)!=set(CAPS) or
            any(type(v) not in (float,int) or not math.isfinite(v) or v<=0 for v in c.values()) for c in limits.values())):
        raise ValueError("Invalid station caps or catalog")
    rows={}
    for s,caps in limits.items():
        rows[s]={}
        for d in designs:
            rec=records.get(s,{}).get(d) or {}
            m=rec.get("metrics",{})
            margins={k:v-m[k] if type(m.get(k)) in (float,int) and math.isfinite(m[k]) else None for k,v in caps.items()}
            if rec.get("gates") is False or any(v is not None and v<0 for v in margins.values()):
                status="ineligible"
            elif rec.get("gates") is True and rec.get("trace_sha256") and all(v is not None for v in margins.values()):
                status="eligible"
            else:
                status="unknown"
            rows[s][d]=dict(status=status,margins=margins,trace_sha256=rec.get("trace_sha256"))
    best=None
    possible=False
    for n in range(1,max_variants+1):
        for variants in itertools.combinations(sorted(designs),n):
            feasible={s:[d for d in variants if opts[d]["status"]=="eligible"] for s,opts in rows.items()}
            possible |= all(any(opts[d]["status"]!="ineligible" for d in variants) for opts in rows.values())
            if all(feasible.values()):
                assignment={s:min(ds,key=lambda d:(records[s][d]["metrics"]["mass_kg"],d)) for s,ds in feasible.items()}
                cost=sum(records[s][d]["metrics"]["mass_kg"] for s,d in assignment.items())
                key=(len(set(assignment.values())),cost,tuple(sorted(assignment.items())))
                if best is None or key<best[0]:
                    best=(key,dict(assignments=assignment,distinct_designs=key[0],sum_station_assembly_mass_kg=cost))
        if best is not None:
            break
    return dict(max_variants=max_variants,limits=limits,rows=rows,selection=best[1] if best else None,
                status="observed_cover" if best else "unresolved" if possible else "no_cover")


def audit(root=io.choice.ROOT):
    records=inventory(root)
    uniform={"indicator":CAPS,"relay":CAPS}
    split={"indicator":dict(CAPS,task_stress_pa=91000.),"relay":dict(CAPS,mass_kg=1.17)}
    cases={k:cover(records,limits,("3.6","3.66"),n) for k,limits,n in (
        ("uniform",uniform,1),("station_limits_single",split,1),("station_limits_mixed",split,2))}
    return dict(schema="daedalus.station_design_cover.v1",sources=dict((RESET,RELAY)),records=records,cases=cases,
                scope="One installed assembly per illustrative station; count distinct designs first, then sum assembly masses. "
                      "Retrospective evaluation only, same two releases across fixtures; no fitting or new simulation.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
