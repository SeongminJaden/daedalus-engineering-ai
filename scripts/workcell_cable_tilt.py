"""Rotation-independent inspection bounds and a direct source contact witness."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from scripts.workcell_cable_registration import ROOT, archive, contacts, scene
from scripts.workcell_cable_sweep import START, END

PARENT = "9b0a5e65e40c074d46a6f919ec286e1939018d02748b5841b659e7af1263fcf2"
HALF_MM = np.array([1., 5., 2.])


def padding(angle_deg, translation_mm):
    if not 0 <= angle_deg <= 4:
        raise ValueError("Expected a tilt limit between zero and four degrees")
    # Each rotated basis vector has transverse norm at most sin(angle).
    # The same bound applies to inverse rotations of the contracted box.
    transverse = np.sqrt(HALF_MM@HALF_MM-HALF_MM**2)
    margin = np.asarray(translation_mm)+transverse*np.sin(np.radians(angle_deg))
    if np.any(margin >= HALF_MM):
        raise ValueError("Empty common tip box")
    return margin


def witness(triangles):
    # Align a source jacket vertex with an interior slice near the low edge.
    vertices = triangles.reshape(-1, 3)*1000
    near = vertices[np.all(abs(vertices-[575., 770., 85.]) < .001, axis=1)]
    point = near[0]
    axis = np.array([-1., 0., 1.])/np.sqrt(2)
    rot = Rotation.from_rotvec(np.radians(2.5)*axis)
    center = np.array([point[0]+.82, 775.1-.05, 86.])
    local = rot.inv().apply(point-center)
    if not START*1000 < center[0] < END*1000 or np.any(abs(local) >= HALF_MM):
        raise ValueError("Source vertex outside the rotated tip")
    return dict(point_mm=point.tolist(), center_mm=center.tolist(), local_mm=local.tolist(),
                axis=axis.tolist(), angle_deg=2.5, translation_mm=[0., -.05, 1.])


def study(export):
    prior = archive("workcell-web-400-cable-registration.json", PARENT)
    origin = archive("workcell-web-400-cable-sweep.json", prior["parent_sha256"])
    errors = np.array(prior["xyz_error_um"])/1000
    rows = []
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        tri = scene(path, origin["sha256"][key])
        if key == "source":
            example = witness(tri)
        for angle in (0., 1.25, 2.5):
            margin = padding(angle, errors)
            inner, outer = {}, {}
            for i in range(8):
                for result, sign in ((inner, -1), (outer, 1)):
                    spans = contacts(tri, .103-i*.009, .7701, margins=sign*margin/1000)
                    if spans:
                        result[str(i)] = spans
                    if angle == 0 and spans != prior["cases"][key][i]["certain_s" if sign < 0 else "possible_s"]:
                        raise ValueError("Translation baseline changed")
            rows.append(dict(model=key, angle_deg=angle, margins_mm=margin.tolist(),
                             inner_s=inner, outer_s=outer))
    return dict(schema="daedalus.cable_tilt.v1", parent_sha256=PARENT, rows=rows,
                source_witness=example, scope="Rotation about the tip center, any axis. "
                "Inner intersections imply contact. Empty outer sweeps imply clearance. "
                "Other cases need a witness or tighter bounds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
