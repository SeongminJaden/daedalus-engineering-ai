"""Compare a supplied workcell with its source under sampled pin tilt."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_bore_depth import FRACTIONS
from scripts.screen_workcell_tilted_bores import ANGLES, AZIMUTHS, profile, section_gap


def compare(source_name, blob):
    if source_name not in PINS:
        raise ValueError("Unknown source")
    raw = (ROOT / source_name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[source_name]:
        raise ValueError("Changed source")
    source, candidate = load(raw), load(blob)
    names = sorted(n for n in source.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected source roster")
    groups = {(a, z): [] for a in ANGLES
              for z in ((0.,) if a == 0 else AZIMUTHS)}
    unresolved = []
    for name in names:
        ref, supplied = mesh_at(source, name), mesh_at(candidate, name)
        center = ref.bounds.mean(axis=0)
        low, high = ref.bounds[:, 1]
        for fraction in FRACTIONS:
            y = low + fraction * (high - low)
            a = profile(ref, center[[0, 2]], y)
            b = None if supplied is None else profile(supplied, center[[0, 2]], y)
            if a is None:
                raise ValueError("Invalid source section")
            if b is None:
                unresolved.append(dict(node=name, fraction=fraction))
                continue
            for (angle, azimuth), rows in groups.items():
                theta = np.deg2rad(azimuth)
                offset = (y - center[1]) * np.tan(np.deg2rad(angle)) * np.array(
                    [np.cos(theta), np.sin(theta)])
                before, after = (section_gap(s, offset, angle) for s in (a, b))
                rows.append(dict(node=name, fraction=fraction, source_um=before, supplied_um=after))
    summaries = []
    for (angle, azimuth), rows in groups.items():
        known = [r for r in rows if r["source_um"] is not None and r["supplied_um"] is not None]
        changed = [r for r in known if (r["source_um"] > 0) != (r["supplied_um"] > 0)]
        summaries.append(dict(tilt_deg=angle, azimuth_deg=azimuth, samples=len(known),
            unresolved=36*len(FRACTIONS)-len(known), changed_bound_sign=len(changed),
            maximum_absolute_delta_um=max((abs(r["source_um"]-r["supplied_um"])
                                           for r in known), default=None),
            changed_witness=changed[0] if changed else None))
    return dict(schema="daedalus.complex_tilt_return.v1", source_sha256=PINS[source_name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), unresolved_sections=unresolved,
                summaries=summaries,
                scope="Fixed source axes and sampled planes with circumscribed tilted-pin "
                      "sections. Nonpositive bounds are inconclusive. No continuous fit, "
                      "contact or service provenance is established.")


def control():
    from scripts.prepare_animated_slide import parse, encode
    source_name = "complex-workcell-002.glb"
    doc, binary = parse((ROOT / source_name).read_bytes())
    shifted, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    missing, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-1"]
    if any(k in shifted for k in ("translation", "rotation", "scale", "matrix", "children")):
        raise ValueError("Unexpected control transform")
    shifted["translation"] = [.000005, 0., 0.]
    missing["name"] = "unidentified-bushing-control"
    return dict(synthetic=True, **compare(source_name, encode(doc, binary)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    if args.control and (args.source or args.candidate) or not args.control and not (args.source and args.candidate):
        parser.error("Provide a source and candidate, or --control")
    print(json.dumps(control() if args.control else compare(args.source, args.candidate.read_bytes()),
                     indent=2, allow_nan=False))
