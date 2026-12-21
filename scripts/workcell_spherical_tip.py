"""Test a rotation-invariant ball probe against the existing cable lanes."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_cable_registration import ROOT, archive, scene

PARENT = "8ba34b7956bea6e353eab812575be25c3c712852735ff0b507514e86f8c35819"
RADIUS = 13.5


def lower_gap(triangles, low, high):
    """Bound swept clearance by enclosing each triangle, subdividing once if needed."""
    def gap(t):
        delta = np.maximum(t.min(axis=1)-high, low-t.max(axis=1))
        return np.linalg.norm(np.maximum(delta, 0), axis=1)-RADIUS

    gaps = gap(triangles)
    mask = gaps <= 0
    if not mask.any():
        return float(gaps.min())
    a, b, c = triangles[mask].transpose(1, 0, 2)
    ab, ac, bc = (a+b)/2, (a+c)/2, (b+c)/2
    cells = [(a, ab, ac), (ab, b, bc), (ac, bc, c), (ab, bc, ac)]
    refined = np.concatenate([np.stack(cell, axis=1) for cell in cells])
    return float(min(gaps[~mask].min(initial=np.inf), gap(refined).min()))


def classify(triangles, vertices, z, clearance, error):
    yz = np.array([770+clearance/1000+RADIUS, z])
    # At the instant the commanded X equals the vertex X, bound every center offset.
    distances = np.linalg.norm(abs(vertices[:, 1:]-yz)+error[1:], axis=1)
    i = distances.argmin()
    upper = float(np.hypot(distances[i], error[0])-RADIUS)
    if upper < 0:
        return dict(status="contact", upper_mm=upper, vertex_mm=vertices[i].tolist())
    lower = lower_gap(triangles, np.r_[25, yz]-error, np.r_[1125, yz]+error)
    return dict(status="clear" if lower > 0 else "unresolved", lower_mm=lower, upper_mm=upper)


def study(export):
    tilt = archive("workcell-web-400-cable-tilt.json", PARENT)
    prior = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    source = archive("workcell-web-400-cable-sweep.json", prior["parent_sha256"])
    error = np.array(prior["xyz_error_um"])/1000
    cases = {}
    for name, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        tri = scene(path, source["sha256"][name])*1000
        vertices = tri.reshape(-1, 3)
        vertices = vertices[(vertices[:, 0] >= 25) & (vertices[:, 0] <= 1125)]
        cases[name] = {str(c):[classify(tri, vertices, 103-9*i, c, error) for i in range(8)]
                       for c in (100, -100, -250)}
    return dict(schema="daedalus.spherical_tip.v1", parent_sha256=PARENT,
                radius_mm=RADIUS, xyz_error_mm=error.tolist(), cases=cases,
                scope="Solid ball only. Same center path in XZ and same nominal bottom height. "
                "No stem, compliance or force response. Retrospective radius choice on job 400.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
