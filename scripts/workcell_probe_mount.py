"""Separate flange clearance from spherical inspection contacts."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.workcell_probe_stem import LENGTH, RADIUS, ROOT, archive

PARENT = "54e0ab9a41a58c9b657ebfcf4c186abb9166c981091daf4abf1abc41c6f55e53"
FLANGE = 25
HEIGHT = 20


def envelope(length, z, error):
    a = np.radians(2.5)
    lateral = FLANGE+(length+HEIGHT)*np.sin(a)
    vertical = FLANGE*np.sin(a)
    low = [25-lateral, 770+RADIUS-.25+length*np.cos(a)-vertical, z-lateral]
    high = [1125+lateral, 770+RADIUS+.1+length+HEIGHT+vertical, z+lateral]
    return np.array(low)-error, np.array(high)+error


def inspect(path, digest, error):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Unexpected workcell geometry")
    model = trimesh.load_scene(path, process=False)
    nodes = sorted(model.graph.nodes_geometry)
    parts = {}
    for node in nodes:
        pose, key = model.graph[node]
        parts[node] = model.geometry[key].copy().apply_transform(pose).apply_scale(1000)
    tri = np.concatenate([part.triangles for part in parts.values()])
    ends = np.cumsum([len(part.faces) for part in parts.values()])
    lower, upper = tri.min(axis=1), tri.max(axis=1)
    rows = []
    for length in (15, 19, 20, LENGTH):
        lanes = []
        for i in range(8):
            a, b = envelope(length, 103-9*i, error)
            delta = np.maximum(lower-b, a-upper)
            gaps = np.linalg.norm(np.maximum(delta, 0), axis=1)
            j = int(gaps.argmin())
            lanes.append(dict(lower_mm=float(gaps[j]), feature=nodes[np.searchsorted(ends,j,side="right")]))
        rows.append(dict(length_mm=length, lanes=lanes))
    # Zero box distance is inconclusive. Verify a real surface point in the
    # vertical short flange at mid-sweep with nominal positive clearance.
    points = trimesh.intersections.mesh_plane(parts["rail-0"], [1,0,0], [575,0,0]).reshape(-1,3)
    base = 770+RADIUS+.1+15
    inside = points[(points[:,1] > base) & (points[:,1] < base+HEIGHT) & (abs(points[:,2]-40) < FLANGE)]
    if not len(inside):
        raise ValueError("Missing short-flange contact witness")
    return dict(rows=rows, lane7_rail_point_mm=inside[inside[:,2].argmax()].tolist())


def study(export):
    stem = archive("workcell-web-400-probe-stem.json", PARENT)
    ball = archive("workcell-web-400-spherical-tip.json", stem["parent_sha256"])
    tilt = archive("workcell-web-400-cable-tilt.json", ball["parent_sha256"])
    reg = archive("workcell-web-400-cable-registration.json", tilt["parent_sha256"])
    source = archive("workcell-web-400-cable-sweep.json", reg["parent_sha256"])
    if stem["length_mm"] != LENGTH or ball["radius_mm"] != RADIUS:
        raise ValueError("Probe dimensions changed")
    cases = {k:inspect(p, source["sha256"][k], ball["xyz_error_mm"])
             for k,p in (("source", ROOT/"complex-workcell-001.glb"), ("export", export))}
    return dict(schema="daedalus.probe_mount.v1", parent_sha256=PARENT, cases=cases,
                radius_mm=FLANGE, height_mm=HEIGHT, scope="Solid cylindrical flange above the stem. "
                "Length measured from ball center to flange base. Same offsets and 2.5 degree cone. "
                "Feature names identify limiting triangle bounds. No arm, compliance or fixtures beyond scene.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
