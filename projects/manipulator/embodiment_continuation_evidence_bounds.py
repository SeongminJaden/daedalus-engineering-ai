"""Necessary conditions for a two-fixture decision with censored suffix evidence."""
import json
import math
from . import embodiment_continuation_episode_panel as panel

PANEL=("embodiment-continuation-episode-panel-v1.json","3e1e68f90f6703668e05d28661ccc4cbeb726b910821d902598045580f475c6e")
MIN_HISTORY_M=.020


def shared_goal_guard(goal, bank, registration):
    """A single authenticated historical point suffices to witness a spacing violation."""
    if goal!=registration["goal_m"] or bank!=registration["history_sha256"]:
        return dict(status="unassessed",witness=None)
    s=registration["spacing"]
    distance=math.dist(goal,s["nearest_historical_m"])
    if goal!=s["goal_m"] or not math.isclose(distance,s["historical_gap_m"],abs_tol=1e-12,rel_tol=0):
        raise ValueError("Historical witness distance mismatch")
    violated=distance<MIN_HISTORY_M
    if violated==registration["checks"]["historical_goal"]:
        raise ValueError("Historical gate inconsistent")
    return dict(status="blocked" if violated else "no_violation_at_witness",
                witness=s["nearest_historical_m"],distance_m=distance,minimum_m=MIN_HISTORY_M)


def prefix_bounds(legs):
    if len(legs)!=2 or any(not l or not l.get("trace") or l.get("passed") is not True for l in legs):
        return None
    peaks={k:max(l["measured"][k] for l in legs) for k in ("requested_nm","stress_pa")}
    if not all(math.isfinite(v) and v>=0 for v in peaks.values()):
        raise ValueError("Invalid prefix peaks")
    return dict(peak_torque_nm=peaks["requested_nm"],peak_stress_pa=peaks["stress_pa"],
                traces=[l["trace"] for l in legs])


def assess(rows, bounds, guard, torque=3.58, stress=91500., deadline=6.5):
    if any(not math.isfinite(x) or x<=0 for x in (torque,stress,deadline)):
        raise ValueError("Invalid caps")
    cells={(r["wall_mm"],r["ticks"],r["task"]):r for r in rows}
    expected={(w,t,task) for w in panel.WALLS for t in panel.CLOCKS for task in ("micrometer","locator")}
    if set(cells)!=expected or len(rows)!=len(cells):
        raise ValueError("Missing or duplicate panel cells")
    out=[]
    for w,t in sorted({(w,t) for w,t,_ in cells}):
        m,l=(cells[w,t,k] for k in ("micrometer","locator"))
        lower=bounds[w]
        reasons=[]
        if lower:
            if lower["peak_stress_pa"]>stress:
                reasons.append("prefix_stress")
            if lower["peak_torque_nm"]>torque:
                reasons.append("prefix_torque")
        if 4+t/32>deadline:
            reasons.append("duration")
        observed=m["metrics"]
        if observed and (m["passed"] is not True or observed["peak_stress_pa"]>stress or observed["peak_torque_nm"]>torque):
            reasons.append("observed_route")
        mic="ineligible" if reasons else "eligible" if observed and m["passed"] is True else "unknown"
        required=guard["status"]=="blocked" or l["status"]=="geometry_excluded"
        both="ineligible" if required or mic=="ineligible" else "unknown"
        out.append(dict(wall_mm=w,ticks=t,micrometer=mic,necessary_failures=reasons,locator_record=l["status"],
                        locator_physical_pass=l["passed"],two_fixture=both,
                        additional_dynamics_could_change_two_fixture_eligibility=both=="unknown"))
    return out


def report(root=panel.fmt.ROOT):
    source=panel.fmt.read(root,*PANEL)["panel"]
    chain=panel.fmt.read(root,*panel.SOURCES["chain"])["evidence"]
    locator=panel.fmt.read(root,*panel.SOURCES["locator"])
    if source["sources"]!=dict(panel.SOURCES.values()) or panel.fmt.digest(locator["registration"])!=locator["registration_sha256"]:
        raise ValueError("Incompatible source lineage")
    p=locator["registration"]
    rows=source["rows"]
    bounds={}
    for w in panel.WALLS:
        design=chain["designs"][w]
        legs=design["policies"][chain["models"]["isotropic"]]
        bounds[w]=prefix_bounds([legs["lattice"],legs["high"]])
        if any(r["model"]!=chain["models"]["isotropic"] or r["arm"]!=design["identity"]["arm_sha256"] or
               (r["task"]=="micrometer" and r["trace"] and r["predecessor"]!=legs["high"]["trace"])
               for r in rows if r["wall_mm"]==w):
            raise ValueError("Unmatched prefix, policy or arm")
    guard=shared_goal_guard(p["goal_m"],p["history_sha256"],p)
    candidates=assess(rows,bounds,guard)
    return dict(schema="daedalus.continuation_evidence_bounds.v1",sources=dict((PANEL,panel.SOURCES["chain"],panel.SOURCES["locator"])),
                assumptions=dict(unchanged_history_sha256=p["history_sha256"],fixed_goal_m=p["goal_m"],
                    prefix_legs=["lattice","high"],caps=dict(torque_nm=3.58,stress_pa=91500.,micrometer_deadline_s=6.5)),
                prefix_lower_bounds=bounds,locator_guard=guard,candidates=candidates,
                potentially_decision_changing_dynamics=sum(r["additional_dynamics_could_change_two_fixture_eligibility"] for r in candidates),
                scope="Identical registered locator goal, bank and 20 mm historical rule required for all six hypothetical options. "
                "Conditional protocol exclusions do not create physical observations. Native reports contain only one attempted "
                "locator registration. Time limit concerns the three-mark micrometer route; no locator travel time is inferred.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
