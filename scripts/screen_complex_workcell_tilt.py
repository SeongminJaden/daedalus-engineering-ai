"""Screen matched workcell sources for rigid-pin angular clearance."""
import hashlib
import json

import numpy as np

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.screen_workcell_tilted_bores import ANGLES, AZIMUTHS, profile, section_gap
from scripts.compare_complex_bore_depth import FRACTIONS


def screen():
    scenes = {}
    for name, digest in PINS.items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Changed source")
        scenes[name] = load(raw)
    baseline, detail = scenes.values()
    names = sorted(n for n in baseline.graph.nodes_geometry if n.startswith("bushing-"))
    other = sorted(n for n in detail.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36 or names != other:
        raise ValueError("Bushing roster mismatch")
    groups = {(angle, azimuth): [] for angle in ANGLES
              for azimuth in ((0.,) if angle == 0 else AZIMUTHS)}
    for name in names:
        meshes = [mesh_at(scene, name) for scene in (baseline, detail)]
        center = meshes[0].bounds.mean(axis=0)
        if not np.allclose(meshes[1].bounds.mean(axis=0), center, atol=1e-7, rtol=0):
            raise ValueError("Changed source axis or depth")
        low, high = meshes[0].bounds[:, 1]
        for fraction in FRACTIONS:
            y = low + fraction * (high - low)
            sections = [profile(mesh, center[[0, 2]], y) for mesh in meshes]
            if any(section is None for section in sections):
                raise ValueError("Invalid source section")
            for (angle, azimuth), rows in groups.items():
                theta = np.deg2rad(azimuth)
                offset = (y - center[1]) * np.tan(np.deg2rad(angle)) * np.array(
                    [np.cos(theta), np.sin(theta)])
                margins = [section_gap(section, offset, angle) for section in sections]
                rows.append(dict(node=name, fraction=fraction, margins_um=margins))
    summaries = []
    for (angle, azimuth), rows in groups.items():
        known = [row for row in rows if all(v is not None for v in row["margins_um"])]
        summaries.append(dict(tilt_deg=angle, azimuth_deg=azimuth, samples=len(rows),
            unresolved=len(rows)-len(known),
            nonpositive_bounds=[sum(row["margins_um"][i] <= 0 for row in known) for i in (0, 1)],
            changed_bound_sign=sum((row["margins_um"][0] > 0) !=
                                   (row["margins_um"][1] > 0) for row in known),
            worst=[min(known, key=lambda row: row["margins_um"][i], default=None) for i in (0, 1)]))
    return dict(schema="daedalus.complex_workcell_tilt.v1", sources=PINS,
                fractions=FRACTIONS, pin_radius_mm=9.98, summaries=summaries,
                scope="Matched source axes and mid-depth pivot, five sampled planes and four "
                      "tilt directions. Circular envelopes conservatively bound tilted pin "
                      "sections. Nonpositive bounds are inconclusive. No continuous fit, "
                      "contact or WEB output is established.")


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, allow_nan=False))
