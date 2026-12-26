"""Resolve sampled tilted-cylinder intersection signs in the complex workcell."""
import hashlib
import json

import numpy as np

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_bore_depth import FRACTIONS
from scripts.screen_workcell_tilted_bores import AZIMUTHS, profile, section_gap

ANGLES = (0., .05, .06, .07, .1)


def ellipse_margin(section, offset, angle, direction, radius=.00998):
    """Return a signed clearance in the affine circle metric, in micrometres."""
    if section is None:
        return None
    centered_radius, inner = section
    direction = np.asarray(direction, float)
    offset = np.asarray(offset, float)
    if (direction.shape != (2,) or offset.shape != (2,) or not np.isfinite(direction).all()
            or not np.isfinite(offset).all() or not np.isclose(np.linalg.norm(direction), 1)
            or not 0 <= angle < 90 or not np.isfinite(radius) or radius <= 0):
        raise ValueError("Invalid cylinder or direction")
    if np.linalg.norm(offset) >= centered_radius:
        return None
    # Compress the ellipse's major axis by cos(theta). The transformed
    # cylinder section is a circle and intersection signs are preserved.
    transform = np.eye(2) + (np.cos(np.deg2rad(angle)) - 1) * np.outer(direction, direction)
    a = (inner[:, 0] - offset) @ transform
    d = (inner[:, 1] - inner[:, 0]) @ transform
    length2 = np.einsum("ij,ij->i", d, d)
    if np.any(length2 <= 0):
        return None
    t = np.clip(-np.einsum("ij,ij->i", a, d) / length2, 0, 1)
    return float((np.linalg.norm(a + t[:, None] * d, axis=1).min() - radius) * 1e6)


def screen():
    cases = []
    for name, sha in PINS.items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha:
            raise ValueError("Changed source")
        scene = load(raw)
        names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("bushing-"))
        if len(names) != 36:
            raise ValueError("Unexpected source roster")
        groups = {(a, z): [] for a in ANGLES for z in ((0.,) if a == 0 else AZIMUTHS)}
        for node in names:
            mesh = mesh_at(scene, node)
            center = mesh.bounds.mean(axis=0)
            lo, hi = mesh.bounds[:, 1]
            for fraction in FRACTIONS:
                y = lo + fraction * (hi - lo)
                section = profile(mesh, center[[0, 2]], y)
                if section is None:
                    raise ValueError("Invalid source section")
                for (angle, azimuth), rows in groups.items():
                    theta = np.deg2rad(azimuth)
                    direction = np.array([np.cos(theta), np.sin(theta)])
                    offset = (y - center[1]) * np.tan(np.deg2rad(angle)) * direction
                    exact = ellipse_margin(section, offset, angle, direction)
                    bound = section_gap(section, offset, angle)
                    rows.append(dict(node=node, fraction=fraction, ellipse_um=exact,
                                     circular_lower_um=bound))
        summaries = []
        for (angle, azimuth), rows in groups.items():
            known = [r for r in rows if r["ellipse_um"] is not None and r["circular_lower_um"] is not None]
            summaries.append(dict(tilt_deg=angle, azimuth_deg=azimuth, samples=len(rows),
                unresolved=len(rows)-len(known),
                nonpositive_ellipse=sum(r["ellipse_um"] <= 0 for r in known),
                nonpositive_circular=sum(r["circular_lower_um"] <= 0 for r in known),
                circular_only_nonpositive=sum(r["circular_lower_um"] <= 0 < r["ellipse_um"] for r in known),
                worst=min(known, key=lambda r: r["ellipse_um"], default=None)))
        cases.append(dict(file=name, sha256=sha, summaries=summaries))
    return dict(schema="daedalus.complex_pin_ellipse.v1", cases=cases,
                scope="Source-only five-plane rigid-cylinder screen. The affine metric preserves "
                      "ellipse intersection signs, not world-space distances. Between-plane "
                      "clearance, contact mechanics and WEB behavior remain unverified.")


def compare(source_name, blob):
    if source_name not in PINS:
        raise ValueError("Unknown source")
    raw = (ROOT / source_name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[source_name]:
        raise ValueError("Changed source")
    source, supplied = load(raw), load(blob)
    names = sorted(n for n in source.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected source roster")
    groups = {(a, z): [] for a in ANGLES for z in ((0.,) if a == 0 else AZIMUTHS)}
    unresolved = []
    for node in names:
        ref, candidate = mesh_at(source, node), mesh_at(supplied, node)
        center = ref.bounds.mean(axis=0)
        lo, hi = ref.bounds[:, 1]
        for fraction in FRACTIONS:
            y = lo + fraction * (hi - lo)
            a = profile(ref, center[[0, 2]], y)
            b = None if candidate is None else profile(candidate, center[[0, 2]], y)
            if a is None:
                raise ValueError("Invalid source section")
            if b is None:
                unresolved.append(dict(node=node, fraction=fraction))
                continue
            for (angle, azimuth), rows in groups.items():
                theta = np.deg2rad(azimuth)
                direction = np.array([np.cos(theta), np.sin(theta)])
                offset = (y - center[1]) * np.tan(np.deg2rad(angle)) * direction
                before, after = (ellipse_margin(s, offset, angle, direction) for s in (a, b))
                rows.append((before, after))
    summaries = []
    for (angle, azimuth), rows in groups.items():
        known = [(a, b) for a, b in rows if a is not None and b is not None]
        summaries.append(dict(tilt_deg=angle, azimuth_deg=azimuth,
            unresolved=36*len(FRACTIONS)-len(known),
            changed_sign=sum((a > 0) != (b > 0) for a, b in known),
            maximum_metric_delta_um=max((abs(a-b) for a, b in known), default=None)))
    return dict(schema="daedalus.complex_pin_ellipse_return.v1", source_sha256=PINS[source_name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), unresolved_sections=unresolved,
                summaries=summaries, scope="Sampled affine ellipse metric. No continuous fit, "
                "contact mechanics or service provenance is established.")


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, allow_nan=False))
