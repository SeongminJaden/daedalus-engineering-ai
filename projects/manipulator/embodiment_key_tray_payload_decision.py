"""Observed first-mark design/schedule selection across two key-tray loads."""
import math

from . import embodiment_key_tray_payload_retime as retime
from . import embodiment_key_tray_midwall_payload as midpoint

MID = ("embodiment-key-tray-midwall-payload-v1.json","6b7e68c3abc8aaa8d55a2c08e3ec0711e20c28746555044a7d0ebb1337e2f72b")
GATES = {"completed","unclipped","stock","stress_pa","displacement_m","tracking","peak_stress","peak_request"}
WALLS = ("4.0","4.05","4.1")
SCHEDULES = (20,32)


def observations():
    pin = retime.data.dataset.pinned
    root = retime.data.dataset.ROOT
    def read(source):
        return pin(root/source[0],source[1])
    mid = read(MID)
    slow = read(midpoint.PARENT)
    fast = read(retime.SOURCE)
    if (mid["parent_sha256"]!=midpoint.PARENT[1] or mid["source_sha256"]!=retime.SOURCE[1]
        or slow["parent_sha256"]!=retime.SOURCE[1] or mid["ticks"]!=[64,16,32]
        or mid["payloads_kg"]!=[.2,.225] or slow["controls"]!=fast["sources"]
        or slow["payload_kg"]!=fast["changed_load_kg"] or slow["payload_kg"]!=.225
        or fast["starting_load_kg"]!=.2 or mid["protocol_sha256"]!=fast["protocol_sha256"]):
        raise ValueError("Incompatible protocol, payload or sources")
    goal = midpoint.common_command(slow["cases"])
    if mid["command_m"]!=goal or mid["policy_sha256"]!=slow["cases"]["4.0"]["policy_sha256"]:
        raise ValueError("Changed policy command")
    observations = {}
    designs = {}
    for wall in ("4.0","4.1"):
        parent = read(fast["sources"][wall])
        a,b = fast["cases"][wall],slow["cases"][wall]
        c = mid["controls"][wall]
        if (b["control_200g"]!=a["baseline"] or b["control_225g"]!=a["loaded"] or c["mark"]!=b["retimed"]
                or any(a[k]!=b[k] or b[k]!=c[k] for k in ("release_sha256","design_sha256"))
                or a["reference_sha256"]!=b["original_reference_sha256"] or a["ik_sha256"]!=b["ik_sha256"]
                or retime.data.digest(parent["release"])!=b["release_sha256"]):
            raise ValueError("Conflicting repeated evidence")
        phases = parent["phases"]
        prep = {n:phases[n] for n in ("movement","hold")}
        designs[wall] = dict(mass_kg=parent["mass_kg"],design_sha256=c["design_sha256"],
                             release_sha256=c["release_sha256"],commissioning=prep)
        observations[wall,200,20]=a["baseline"]
        observations[wall,225,20]=a["loaded"]
        observations[wall,225,32]=b["retimed"]
    designs["4.05"] = dict(mass_kg=mid["mass_kg"],design_sha256=mid["geometry"]["design_sha256"],
                            release_sha256=mid["release_sha256"],commissioning={n:r["phase"] for n,r in mid["phases"].items()})
    observations["4.05",225,32]=mid["mark"]["metrics"] if mid["mark"] else None
    return designs,observations,goal,mid["policy_sha256"]


def score(design,mark,ticks,load,require_matching_commission):
    if require_matching_commission and load!=200:
        return dict(status="unknown",reason="no commissioning at requested load",metrics=None)
    if mark is None:
        return dict(status="unknown",reason="unobserved design/load/schedule",metrics=None)
    if (set(mark["checks"])!=GATES or not mark["trace_sha256"] or
            any(type(v) is not bool for v in mark["checks"].values()) or
            mark["passed"]!=all(mark["checks"].values()) or
            not all(math.isfinite(mark[k]) for k in ("stress_pa","peak_requested_nm","error_m"))):
        raise ValueError("Incomplete mark gate evidence")
    phases=design["commissioning"]
    failed=[name for name,p in phases.items() if p["status"]=="failed"]
    failed.extend(k for k,v in mark["checks"].items() if not v)
    if set(phases)!={"movement","hold"} or any(p.get("metrics") is None for p in phases.values()):
        return dict(status="unknown",reason="incomplete commissioning",metrics=None)
    if any(p["status"]!="passed" for p in phases.values()) and not failed:
        return dict(status="unknown",reason="unconfirmed release",metrics=None)
    stress=max(mark["stress_pa"],*(p["metrics"]["stress_pa"] for p in phases.values()))
    torque=max(mark["peak_requested_nm"],*(p["metrics"]["requested_nm"] for p in phases.values()))
    elapsed=sum(p["metrics"]["observed_s"] for p in phases.values())+ticks/32
    margins=dict(mass_kg=1.33-design["mass_kg"],stress_pa=95000.-stress,requested_nm=4.-torque,deadline_s=3.5-elapsed)
    failed.extend(k for k,v in margins.items() if v<0)
    return dict(status="failed" if failed else "eligible",failures=sorted(set(failed)),margins=margins,
                metrics=dict(stress_pa=stress,requested_nm=torque,elapsed_s=elapsed,endpoint_error_m=mark["error_m"]),
                trace_sha256=mark["trace_sha256"])


def decide(designs, observations, loads, require_matching_commission=False):
    rows={}
    for wall in WALLS:
        for ticks in SCHEDULES:
            scores={str(g):score(designs[wall],observations.get((wall,g,ticks)),ticks,g,require_matching_commission)
                    for g in loads}
            states={s["status"] for s in scores.values()}
            status="failed" if "failed" in states else "unknown" if "unknown" in states else "eligible"
            rows[f"{wall}/{ticks}"]=dict(status=status,scores=scores,mass_kg=designs[wall]["mass_kg"],ticks=ticks)
    eligible=[key for key,r in rows.items() if r["status"]=="eligible"]
    choice=min(eligible,key=lambda k:(rows[k]["mass_kg"],rows[k]["ticks"],k),default=None)
    return dict(loads_g=loads,require_matching_commission=require_matching_commission,choice=choice,options=rows)


def audit():
    designs,rows,goal,model=observations()
    return dict(schema="daedalus.key_tray_payload_decision.v1",sources=dict([MID,midpoint.PARENT,retime.SOURCE]),
                goal_m=goal,policy_sha256=model,designs=designs,ranking=["minimum eligible mass","minimum ticks","identifier"],
                caps=dict(mass_kg=1.33,deadline_s=3.5,stress_pa=95000.,requested_nm=4.),
                scenarios=dict(nominal=decide(designs,rows,[200]),load_step=decide(designs,rows,[225]),
                               two_load=decide(designs,rows,[200,225]),commissioned_225=decide(designs,rows,[225],True)),
                scope="Retrospective first mark only. 225 g mark starts from 200 g commissioning. "
                      "The 4.05 mm option replays the issued Cartesian command. Suffix outside decision scope.")


if __name__=="__main__":
    print(retime.data.dataset.prior.encoded(audit()),end="")
