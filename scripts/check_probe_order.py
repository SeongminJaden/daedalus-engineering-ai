"""Order four workcell visits to shorten positive inspections under missing returns."""
import hashlib
from itertools import permutations
import json
from pathlib import Path


def visit_counts(parts, order, losses):
    # A first observed outlier ends the scan. An adversary can suppress the
    # first 'losses' reliable outliers in total, including across visits.
    visits = []
    for row in parts:
        seen = 0
        for index,angle in enumerate(order,1):
            seen += row["minimum_outliers"][angle]
            if seen>losses:
                break
        visits.append(index)
    return visits


def best_order(parts, losses):
    return min(permutations(range(4)),key=lambda order:sum(visit_counts(parts,order,losses)))


def evaluate(parts, order, losses):
    counts = visit_counts(parts,order,losses)
    # Between consecutive inspections only. Entry and exit poses are unspecified.
    arcs = [min(abs(a-b),4-abs(a-b)) for a,b in zip(order,order[1:])]
    travel = sum(sum(arcs[:n-1]) for n in counts)
    return dict(quarter_turns=travel,angles_deg=[90*i for i in order],visits=sum(counts),
                stop_histogram=[counts.count(k) for k in range(1,5)])


def study(data):
    path = data/"workcell-web-400-quarter-turns.json"
    raw = path.read_bytes()
    prior = json.loads(raw)
    parts = prior["rows"]
    if len(parts)!=36 or any(sum(r["minimum_outliers"])!=r["total"] for r in parts):
        raise ValueError("Expected the complete four-visit control")
    report = []
    for losses in range(3):
        folds = []
        for tray in range(4):
            held = [r for r in parts if r["name"].startswith(f"bushing-{tray}-")]
            if len(held)!=9:
                raise ValueError("Incomplete tray")
            order = best_order([r for r in parts if r not in held],losses)
            folds.append(dict(tray=tray,**evaluate(held,order,losses)))
        report.append(dict(losses=losses,protected=sum(r["total"]>losses for r in parts),
                           original=evaluate(parts,range(4),losses),
                           optimized=evaluate(parts,best_order(parts,losses),losses),
                           excluded_visits=sum(r["visits"] for r in folds),
                           excluded_quarter_turns=sum(r["quarter_turns"] for r in folds),folds=folds))
    return dict(sha256=prior["sha256"],control_sha256=hashlib.sha256(raw).hexdigest(),
                worst_cases=report)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2))
