"""Compare three visits at the same sixteen-reading budget on archived job 400."""
import hashlib
from itertools import permutations
import json
from pathlib import Path


def scores(parts, pair, skip):
    if pair==skip:
        raise ValueError("The mirrored visit cannot be omitted")
    def minimum(row):
        singles = row["minimum_outliers"]
        return sum(singles)-singles[pair]-singles[skip]+row["paired"][pair]
    totals = [minimum(row) for row in parts]
    return [sum(n>loss for n in totals) for loss in range(3)]


def choose(parts):
    # Maximize two-loss coverage first. Resolve ties by angle order.
    return max(permutations(range(4),2),key=lambda p:scores(parts,*p)[::-1])


def study(data):
    path = data/"workcell-web-400-mirror.json"
    prior = json.loads(path.read_bytes())
    base = json.loads((data/"workcell-web-400-quarter-turns.json").read_text())
    rows = prior["rows"]
    if prior["sha256"]!=base["sha256"] or len(rows)!=36 or any(
        r["name"]!=b["name"] or r["minimum_outliers"]!=b["minimum_outliers"]
        for r,b in zip(rows,base["rows"],strict=True)):
        raise ValueError("Four-visit control mismatch")
    cases = [dict(eight_site_deg=90*p,omitted_deg=90*s,coverage=scores(rows,p,s))
             for p,s in permutations(range(4),2)]
    folds = []
    for tray in range(4):
        test = [r for r in rows if r["name"].startswith(f"bushing-{tray}-")]
        if len(test)!=9:
            raise ValueError("Expected nine bushings per tray")
        train = [r for r in rows if r not in test]
        p,s = choose(train)
        folds.append(dict(excluded_tray=tray,eight_site_deg=90*p,omitted_deg=90*s,
                          training=scores(train,p,s),held_out=scores(test,p,s)))
    return dict(sha256=prior["sha256"],mirror_report_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                cases=cases,folds=folds,held_out_total=list(map(sum,zip(*(f["held_out"] for f in folds)))))


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2))
