"""Evaluate visual circle disagreement as a pre-insertion rejection rule."""
import json
import math

from scripts.workcell_diagonal_entry import read

PARENT = "a2adc7581fcae3b2c6862e07090e1cdc68519b64185f16c2c69c2c4c28cdc3ef"
LIMIT_UM = 20.0  # nominal radial allowance, before polygonal approximation


def screen(inner, outer):
    if len(inner) != 2 or len(outer) != 2 or not all(map(math.isfinite, (*inner, *outer))):
        raise ValueError("Expected two finite planar centres")
    separation = math.dist(inner, outer) * 1e6
    return separation, separation <= LIMIT_UM


def study():
    data = json.loads(read("workcell-ring-heights-400.json", PARENT))
    sections = {(r["scene"], r["name"], r["method"]): r for r in data["rows"]}
    rows = []
    for (scene, name, method), outer in sorted(sections.items()):
        if method != "outer_mid":
            continue
        inner = sections[scene, name, "inner_mid"]
        # Common reference translation cancels in the difference.
        distance, accepted = screen(inner["offset_xz_m"], outer["offset_xz_m"])
        gap = outer["gap_um"]
        rows.append(dict(scene=scene, name=name, separation_um=distance, accepted=accepted,
                         evaluation_gap_um=gap, contact=gap <= 0))
    counts = {}
    for scene in ("source", "export"):
        sample = [r for r in rows if r["scene"] == scene]
        counts[scene] = {decision+"_"+result: sum(r["accepted"] == accept and r["contact"] == contact
                                                   for r in sample)
                         for decision, accept in (("accept", True), ("reject", False))
                         for result, contact in (("pass", False), ("contact", True))}
    return dict(schema="daedalus.workcell_ring_screen.v1", parent_sha256=PARENT,
                threshold_um=LIMIT_UM, target="outer_mid", comparator="inner_mid",
                scope="Archived geometry. Visual centre separation only. Evaluate accepted and rejected "
                      "sites by simulated vertical pin passage against the source collision layer.",
                counts=counts, rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
