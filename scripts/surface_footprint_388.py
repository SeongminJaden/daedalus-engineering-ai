"""Trace bilinear texel centres back to planar locations without reading pixel colours."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.surface_filter_388 import ARCHIVE, factor, textured_surface, uv_probes


def inverse(uv, xy, size):
    """Return the unique XY position under each texel centre, including shared edges."""
    (xmin, ymin), (xmax, ymax) = uv.min(axis=1).T, uv.max(axis=1).T
    basis = (uv[:, 1:] - uv[:, :1]).transpose(0, 2, 1)
    usable = np.abs(np.linalg.det(basis)) > 1e-16

    @lru_cache(maxsize=1200)
    def lookup(i, j):
        point = (np.array([i, j]) + .5) / size
        u, v = point
        possible = usable & (xmin <= u) & (u <= xmax) & (ymin <= v) & (v <= ymax)
        hits = []
        for k in np.flatnonzero(possible):
            a, b = np.linalg.solve(basis[k], point - uv[k, 0])
            weights = np.array([1-a-b, a, b])
            if weights.min() >= -1e-12:
                hits.append(weights @ xy[k])
        if not hits:
            return "uncovered", None
        if np.ptp(hits, axis=0).max() > 1e-9:
            return "ambiguous", None
        return "unique", np.mean(hits, axis=0)
    return lookup


def footprint(mesh, probes, size):
    lookup = inverse(mesh.visual.uv[mesh.faces], mesh.triangles[:, :, :2], size)
    counts = dict(local=0, distant=0, uncovered=0, ambiguous=0)
    for x, y, _, u, v in probes:
        # V increases upwards here, so j counts texels from the lower edge.
        pos = np.array([u, v]) * size - .5
        start = np.floor(pos).astype(int)
        events = set()
        for shift in ((0, 0), (0, 1), (1, 0), (1, 1)):
            cell = start + shift
            if np.any(np.abs(cell-pos) >= 1):
                continue
            status, point = lookup(*(cell % size))
            if status != "unique":
                events.add(status)
            elif np.linalg.norm(point - [x, y]) > .05:
                events.add("distant")
        for key in events or {"local"}:
            counts[key] += 1
    return dict(size_px=list(size), **counts)


def study(blob):
    factor(blob)
    mesh, image = textured_surface(blob)
    probes = list(uv_probes(mesh))
    if len(probes) != 289:
        raise ValueError("Incomplete grid")
    size = image.shape[1], image.shape[0]
    return [footprint(mesh, probes, (size[0]*s, size[1]*s)) for s in (1, 2, 4, 8)]


def archive(source, web):
    record = json.loads(ARCHIVE.read_bytes())
    for key, blob in (("source", source), ("returned", web)):
        if sha256(blob).hexdigest() != record[key]["sha256"]:
            raise ValueError(f"Unexpected job 388 {key}")
    trials = study(web)
    mesh, _ = textured_surface(source)
    return dict(schema="daedalus.surface_footprint.v1", source_sha256=record["source"]["sha256"],
                returned_sha256=record["returned"]["sha256"], probes=289, radius_mm=50,
                scope="Geometric support only. Flags may overlap. Larger grids are hypothetical.",
                matched_source=footprint(mesh, list(uv_probes(mesh)), trials[0]["size_px"]),
                returned_layout=trials)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--archive", type=Path, nargs=2)
    mode.add_argument("--candidate", type=Path)
    args = parser.parse_args()
    if args.archive:
        result = archive(*(p.read_bytes() for p in args.archive))
    else:
        data = args.candidate.read_bytes()
        result = dict(candidate_sha256=sha256(data).hexdigest(), layout=study(data))
    print(json.dumps(result, indent=2, allow_nan=False))
