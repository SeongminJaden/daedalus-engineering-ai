"""Recover alternating jacket classes from contiguous color observations without absolute position."""
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
SCAN = "105d9587ae65ed30c0dba783013369874cabc08cb042b9d52a01a33d6821bc93"


def score(colors, width, *, reversible):
    """Each contiguous crop and permitted viewing direction has equal weight."""
    if not 1 <= width <= len(colors):
        raise ValueError("Invalid visible span")
    groups = defaultdict(Counter)
    for start in range(len(colors)-width+1):
        for step in ((1,-1) if reversible else (1,)):
            indices = range(start,start+width)[::step]
            code = tuple(colors[i] for i in indices)
            groups[code][indices[0] % 2] += 1
    # In an alternating bundle the first class determines every other label.
    total = sum(sum(v.values()) for v in groups.values())
    correct = sum(max(v.values()) for v in groups.values())
    certain = sum(sum(v.values()) for v in groups.values() if len(v)==1)
    return dict(width=width, views=total, distinct=len(groups), best_correct=correct,
                unambiguous=certain, majority_only=max(sum(v[p] for v in groups.values()) for p in (0,1)))


def sequence(row):
    if any(row[k] for k in ("ambiguous","missed","unknown","unexpected_owner")):
        raise ValueError("Unresolved first hits")
    colors = row["colors_per_strand"]
    if (len(colors)!=8 or any(len(c)!=1 for c in colors)
            or row["resolved_by_strand"] != [row["stations"]*3]*8):
        raise ValueError("Expected eight fully sampled uniform jackets")
    return tuple(tuple(c[0]) for c in colors)


def study():
    raw = (ROOT/"workcell-web-400-jacket-scan.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SCAN:
        raise ValueError("First-hit archive changed")
    cases = {}
    for name, row in json.loads(raw)["cases"].items():
        colors = sequence(row)
        cases[name] = dict(sha256=row["sha256"], codes=colors, symmetric=colors==colors[::-1],
                           directed=[score(colors,w,reversible=False) for w in range(1,9)],
                           unknown_direction=[score(colors,w,reversible=True) for w in range(1,9)])
    return dict(schema="daedalus.jacket_windows.v1", scan_sha256=SCAN, cases=cases,
                scope="Lookup ceiling on the same bundle. Equal crop starts and allowed directions. "
                      "Labels follow alternating source positions even for grouped control. No absolute "
                      "position, node names, geometry or illumination. Counts are overlapping views.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
