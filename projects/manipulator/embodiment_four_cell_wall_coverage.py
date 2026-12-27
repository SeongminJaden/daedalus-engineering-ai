"""Require measured wall offsets at specified reset/fixture cells of the 150 g design choice."""
from . import embodiment_four_cell_choice as four
from . import embodiment_indicator_tolerance_choice as walls

split = four.split
PARENT = ("embodiment-four-cell-choice-v1.json",
          "195d04f57a04806fa4f323473537c0a9357e8f048e079c3623e5b358f4574be0")
LOW = "embodiment-indicator-lower-tolerance-v1.json"
COVERAGE = {
    "nominal": (),
    "lower_at_original_indicator": ((-10, "original_indicator"),),
    "lower_at_every_cell": tuple((-10, c) for c in four.CELLS),
    "both_at_every_cell": tuple((o, c) for o in (-10, 10) for c in four.CELLS),
}


def lower_evidence(low, matched):
    original = matched["comparison"]["development"]
    task = original["task"]
    proto = low["task_protocol"]
    identity = low["identity"]
    reset = low["phases"]["movement"]["run"]["trace"][0]
    nominal_name="embodiment-indicator-intermediate-wall-v1.json"
    if (low["sources"].get(nominal_name)!=walls.PINS[nominal_name] or low["section_mm"] != [40,80,3.59] or low["offset_mm"] != -.01 or low["task_ticks"] != 64
            or proto["identity"] != identity or proto["model_sha256"] != task["policy_sha256"]
            or proto["payload_kg"] != task["payload_kg"] or proto["goal_m"] != task["goal_m"]
            or split.digest({k:reset[k] for k in low["release"]}) != task["initial_state_sha256"]
            or any(proto[k]!=matched["trial"]["protocol"][k] for k in ("caps","limits"))
            or identity["drive"] != original["rows"]["3.60"]["identity"]["drive"]):
        raise ValueError("Mismatched sampled wall, reset or task protocol")
    record = walls.record(low,low["result"],identity,64,proto)
    for row in original["rows"].values():
        if (row["identity"]["arm_sha256"]==identity["arm_sha256"] or row["release"]==record["release_sha256"]
                or set(record["trace_sha256"]).intersection([*row["commission"],row["task_trace"]])):
            raise ValueError("Reused nominal plant or commissioning evidence")
    run=low["result"]["run"]
    return dict(identity=identity, release_sha256=record["release_sha256"],commission=record["trace_sha256"][:2],
                task_trace=run["trace_sha256"],action=low["result"]["action"]["status"],passed=record["original_gates"],
                metrics=dict(mass_kg=identity["mass_kg"],requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                             tracking_m=run["trace"][-1]["error_m"],task_s=run["ticks"]/32))


def choose(nominal, identities, lower, coverage):
    requirements = COVERAGE[coverage]
    rows = {}
    for wall, base in nominal["designs"].items():
        offsets = []
        for offset, cell in requirements:
            witness = lower if (wall,offset,cell)==("3.60",-10,"original_indicator") else None
            assessment = split.verdict(witness or dict(metrics={},passed=None,action=None,task_trace=None),nominal["caps"])
            offsets.append(dict(offset_um=offset,cell=cell,**assessment,
                                task_trace=witness["task_trace"] if witness else None))
        statuses = [base["status"],*(x["status"] for x in offsets)]
        status = "ineligible" if "ineligible" in statuses else "eligible" if all(s=="eligible" for s in statuses) else "unknown"
        rows[wall] = dict(status=status,nominal_status=base["status"],samples=offsets,
                          observed=base["observed"]+sum(bool(x["task_trace"]) for x in offsets),
                          required=len(four.CELLS)+len(offsets))
    eligible=sorted((w for w,r in rows.items() if r["status"]=="eligible"),key=lambda w:(identities[w]["mass_kg"],w))
    return dict(designs=rows,eligible=eligible,selected=next(iter(eligible),None))


def audit(root=walls.ROOT):
    parent,matched,low=[split.io.read(root,ref) for ref in (PARENT,four.contrasts.MATCHED,(LOW,walls.PINS[LOW]))]
    if parent["sources"].get(four.contrasts.MATCHED[0])!=four.contrasts.MATCHED[1]:
        raise ValueError("Unmatched nominal choice source")
    sample=lower_evidence(low,matched)
    decisions={}
    for k,s in parent["scenarios"].items():
        nominal=s["four_cell_decision"]
        decisions[k]={c:choose(nominal,parent["identity"],sample,c) for c in COVERAGE}
        if decisions[k]["nominal"]["selected"]!=nominal["selected"]:
            raise ValueError("Nominal choice parity failed")
    return dict(schema="daedalus.four_cell_wall_coverage.v1",sources=dict((PARENT,four.contrasts.MATCHED,(LOW,walls.PINS[LOW]))),
                nominal_identities=parent["identity"],nominal_cells=list(four.CELLS),lower_sample=sample,
                caps={k:s["four_cell_decision"]["caps"] for k,s in parent["scenarios"].items()},decisions=decisions,
                scope="Minimum nominal mass across the four required nominal cells plus the named discrete samples. "
                      "Physical gates include commissioning. Numeric caps apply to each task motion and its actual mass. "
                      "One independently commissioned lower-wall sample on the original indicator. Untested cells remain unknown; "
                      "this retrospective synthetic screen cannot certify a continuous tolerance interval.")


if __name__=="__main__":
    print(walls.encoded(audit()),end="")
