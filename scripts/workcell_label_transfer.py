"""Audit overhead label transfer on fixed patches in the synthetic workcell."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
import re
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def sites():
    for i in range(24):
        yield f"roller-{i:02}", .05*i, -.20
        for j, z in enumerate((.0025, -.4025)):
            yield f"pin-{i:02}-{j}", .05*i, z
    for i in range(8):
        yield f"cable-{i}", .575, .103-.009*i
    for i in range(4):
        x = .06 + .27*i
        yield f"bin-{i}", x, -.62
        for j in range(9):
            yield f"bushing-{i}-{j}", x + (j%3-1)*.07 + .014, -.62 - (j//3-1)*.07


def sample(scene, *, points=None, offsets=None, omit=()):
    # Cull only in projection. Keep every potential occluder regardless of height.
    points = list(sites() if points is None else points)
    xy = np.asarray([p[1:] for p in points])
    if offsets is None:
        offsets = .001*np.array(list(product((-1, 0, 1), repeat=2)))
    offsets = np.asarray(offsets)
    if offsets.ndim == 2:
        offsets = np.broadcast_to(offsets, (len(points), *offsets.shape))
    if offsets.ndim != 3 or offsets.shape[0] != len(points) or offsets.shape[2] != 2:
        raise ValueError("Expected shared or per-site XZ offsets")
    extent = np.max(np.abs(offsets), axis=(0,1)) + 1e-9
    depths = np.full(offsets.shape[:2], -np.inf)
    owners = np.full(depths.shape, "", dtype=object)
    references = Counter(scene.graph[node][1] for node in scene.graph.nodes_geometry)
    for mesh in scene.dump():
        name = mesh.metadata.get("name", "")
        if references[name] > 1:
            name = mesh.metadata.get("node", "")
        if mesh.metadata.get("node", name) in omit:
            continue
        triangles = mesh.triangles
        lo = triangles.min(axis=1)[:, [0, 2]] - extent
        hi = triangles.max(axis=1)[:, [0, 2]] + extent
        possible = ((xy >= lo.min(axis=0)) & (xy <= hi.max(axis=0))).all(axis=1)
        for i in np.flatnonzero(possible):
            keep = ((xy[i] >= lo) & (xy[i] <= hi)).all(axis=1)
            if not keep.any():
                continue
            part = mesh.submesh([keep], append=True, repair=False)
            z, labels = first_hits([(name, part)], 1, 1, *(xy[i]+offsets[i]).T)
            nearer = z > depths[i]
            depths[i, nearer], owners[i, nearer] = z[nearer], labels[nearer]
    return depths, owners


def summarize(source, candidate):
    ref, expected = source
    depth, observed = candidate
    roster = np.array([p[0] for p in sites()])
    if not np.isfinite(ref).all() or not np.all(expected == roster[:, None]):
        raise ValueError("Source patches must first hit their authored owners")
    if depth.shape != ref.shape or observed.shape != ref.shape:
        raise ValueError("Patch shape mismatch")
    labels = np.array([re.sub(r"_\d+$", "", name) for name in observed.flat]).reshape(ref.shape)
    match = (labels == expected) & np.isfinite(depth)
    near = np.abs(depth-ref) <= .0005
    groups = {}
    for family in sorted({name.split("-")[0] for name in roster}):
        subset = np.char.startswith(roster, family+"-")
        groups[family] = dict(sites=int(subset.sum()), rays=int(match[subset].size),
                              depth_pass=int(near[subset].sum()), name_match=int(match[subset].sum()),
                              both=int((near & match)[subset].sum()),
                              mismatched_owners=dict(Counter(str(n) or "unlabelled" for n in labels[subset][~match[subset]])))
    return groups


def compare(path):
    record = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    source = ROOT/"complex-workcell-001.glb"
    if sha256(source.read_bytes()).hexdigest() != record["source"]["sha256"]:
        raise ValueError("Source digest mismatch")
    digest = sha256(path.read_bytes()).hexdigest()
    groups = summarize(*(sample(trimesh.load_scene(p, process=False)) for p in (source, path)))
    return dict(schema="daedalus.workcell_labels.v1", source_sha256=record["source"]["sha256"],
                candidate_sha256=digest, matches_job_400=digest == record["export"]["sha256"],
                pitch_mm=1, depth_limit_mm=.5, groups=groups)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(compare(parser.parse_args().candidate), indent=2, sort_keys=True))
