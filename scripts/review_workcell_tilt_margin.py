"""Bracket sampled centered-pin tilt transitions on closed workcell bushings."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import check_workcell_tilted_gauge as gauge
from scripts import review_workcell_bore_sections as sections
from scripts import review_workcell_surface_topology as topology

AZIMUTHS = (0., 90., 180., 270.)
UPPER_DEG = .01
STEPS = 12


def transition(triangles, origin, azimuth):
    invariant = topology.invariants(triangles)
    if (invariant["components"] != 1 or invariant["boundary_edges"] or invariant["nonmanifold_edges"]
            or invariant["degenerate_triangles"]):
        return dict(status="unresolved", reason="Open or nonmanifold surface")
    height = np.ptp(triangles[:, :, 1])
    center_section = sections.sections(triangles, origin, height)[1]
    if center_section["status"] != "measured":
        return dict(status="unresolved", reason="Source-axis bore section not resolved")

    def clearance(angle):
        return gauge.gauge(triangles, origin, angle, azimuth)["clearance_um"]

    lo, hi = 0., UPPER_DEG
    low, high = clearance(lo), clearance(hi)
    if low <= 0:
        return dict(status="initial_interference", zero_um=low, upper_um=high)
    if high > 0:
        return dict(status="unbracketed", zero_um=low, upper_um=high)
    for _ in range(STEPS):
        mid = (lo+hi)/2
        value = clearance(mid)
        if value > 0:
            lo, low = mid, value
        else:
            hi, high = mid, value
    return dict(status="bracketed", positive_deg=lo, nonpositive_deg=hi,
                positive_um=low, nonpositive_um=high)


def compare(source, candidate):
    a, ab = sections.material.parse(source)
    b, bb = sections.material.parse(candidate)
    nodes = {}
    for name in sections.material.texture.bank.NAMES[:12]:
        x = sections.material.binding(a, ab, name)[0]
        y = sections.material.binding(b, bb, name)[0]
        v = x.reshape(-1, 3).astype(float)
        origin = (v.min(axis=0)+v.max(axis=0))/2
        nodes[name] = []
        for azimuth in AZIMUTHS:
            before, after = transition(x, origin, azimuth), transition(y, origin, azimuth)
            delta = None
            if before["status"] == after["status"] == "bracketed":
                delta = [after["positive_deg"]-before["nonpositive_deg"],
                         after["nonpositive_deg"]-before["positive_deg"]]
            nodes[name].append(dict(azimuth_deg=azimuth, source=before, candidate=after,
                                    transition_difference_deg=delta))
    return dict(schema="daedalus.workcell_tilt_margin.v1", source_sha256=sections.material.digest(source),
                candidate_sha256=sections.material.digest(candidate), upper_deg=UPPER_DEG, steps=STEPS,
                nodes=nodes, scope="One sign-change bracket per sampled azimuth for an infinite rigid "
                "cylinder through the source midpoint. Bisection does not establish the first "
                "crossing, continuous insertion, contact forces or hardware clearance.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    source, _ = sections.material.build()
    print(json.dumps(compare(source, args.candidate.read_bytes()), indent=2, allow_nan=False))
