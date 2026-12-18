"""Bound pin diameter for a fixed-axis insertion with radial registration error."""
import hashlib
import json
import math
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-comparison-400.json"
DIGEST = "81567bee8c1e369eb02585669aeeea2efd6973c5a5a8269704ea58d1be368525"


def strict_limit(reference_um, gap_um, oversize_um, offset_um):
    return math.ceil(reference_um + 2 * (gap_um - offset_um) - oversize_um) - 1


def study():
    raw = ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Workcell comparison archive changed")
    data = json.loads(raw)
    diameter = round(data["pin_diameter_mm"] * 1000)
    oversize, offset = 10, 25
    results = {}
    for name in ("source", "local", "candidate"):
        sites = data[name]["bushings"]
        gaps = sites["radial_gap_um"]
        limiting = min(gaps, key=gaps.get)
        margin = min(gaps.values()) - offset - oversize / 2
        limit = strict_limit(diameter, gaps[limiting], oversize, offset)
        results[name] = dict(limiting_site=limiting, closed_sites=sites["closed"],
                             worst_reference_margin_um=margin, max_nominal_surface_only_um=limit,
                             margin_at_limit_um=margin + (diameter - limit) / 2)
    return dict(schema="daedalus.workcell_pin_budget.v1", archive_sha256=DIGEST,
                reference_diameter_um=diameter, diameter_oversize_um=oversize,
                radial_offset_um=offset, representations=results,
                scope="Projected surface distance only. Open meshes cannot certify solid fit.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
