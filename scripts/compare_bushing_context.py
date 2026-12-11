"""Compare the same sixteen depth stencils on an isolated and a workcell bushing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_probe_tilt import bushings, tilt


def compare(source, mixed, isolated):
    name = "bushing-3-0"
    original = bushings(source)[name]
    center = original.bounds.mean(axis=0)[[0, 2]]
    result = {}
    for label, path, part in (("source", source, original), ("workcell", mixed, bushings(mixed)[name]),
                              ("isolated", isolated, trimesh.load_scene(isolated, process=False).to_mesh())):
        values = tilt(part, center)
        result[label] = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                             triangles=len(part.faces), site_tilts_deg=values.tolist(),
                             maximum_deg=float(values.max()), sites_above_5_deg=int(np.sum(values > 5)))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "mixed", "isolated"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.mixed, args.isolated), indent=2))
