"""Recover the same eleven job 400 confirmations after removing site 5 at one view."""
import hashlib
from itertools import permutations
import json
from pathlib import Path

from scripts.check_field_travel import closed_route
from scripts.check_site_omission import retained
from scripts.check_three_dropouts import optimize


def study(data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("site-omission","three-dropouts","magnitudes","dropout-travel")}
    omission,plan,archive,travel = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(omission["inputs"][k]!=hashes[k] for k in ("three-dropouts","magnitudes"))
            or travel["plan_sha256"]!=hashes["three-dropouts"]):
        raise ValueError("Inspection controls changed")
    stops = plan["stops"]
    index = stops.index([90,250])
    targets = plan["capped_confirmed"]
    for name,record in omission["results"].items():
        minima = archive["results"][name]["minima"]
        for row in record["rows"]:
            values = minima[row["name"]]
            before,after = row["stop_minima"]
            if values[index]!=before or after>before:
                raise ValueError("Invalid omission replay")
            values[index] = after
        if name=="workcell.glb" and any(any(v) for v in minima.values()):
            raise ValueError("Source control triggered")
    evidence = archive["results"]["decoded.glb"]["minima"]
    best = optimize(stops,evidence,targets)
    baseline = [c for c in travel["cases"] if c["plan"]=="reallocated"]
    cases = []
    for counts in (plan["capped_counts"],best["capped_counts"],best["counts"]):
        scores = {k:retained(evidence[k],stops,counts) for k in targets}
        groups = []
        for angle in sorted({a for a,_ in stops}):
            active = [(a,x,n) for (a,x),n in zip(stops,counts,strict=True) if a==angle and n]
            groups.append(list(permutations(active)))
        routes = []
        for prior in baseline:
            motion = {k:prior[k] for k in ("roll_speed_deg_s","roll_acceleration_deg_s2","settle_ms","concurrent")}
            route = closed_route(groups,travel["speed_mm_s"],travel["acceleration_mm_s2"],motion)
            total = round(route["travel_ms"]+travel["exposure_ms"]*sum(counts),6)
            routes.append(dict(**motion,**route,total_ms=total,delta_ms=round(total-prior["total_ms"],6)))
        cases.append(dict(counts=counts,visits=sum(counts),retained=scores,
                          missing=[k for k,v in scores.items() if v<4],routes=routes))
    return dict(inputs=hashes,targets=targets,stops=stops,best_at_most_17=best["best_at_most_17"],
                minimum_visits=best["visits"],cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
