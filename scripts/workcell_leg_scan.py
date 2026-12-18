"""Inspect separated workbench supports without reading part labels."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.workcell_leg_caps import DOCS, DROP, LEGS


def separate(scene):
    """Use the low vertices of each scene node to locate a single support."""
    found = set()
    pieces = []
    for node in scene.graph.nodes_geometry:
        pose, key = scene.graph[node]
        mesh = scene.geometry[key].copy().apply_transform(pose)
        feet = mesh.vertices[mesh.vertices[:, 1] < .001][:, [0, 2]]
        if len(feet):
            matches = [label for label, center in LEGS.items()
                       if np.max(np.abs(feet-center)) < .031]
            if len(matches) != 1 or matches[0] in found:
                raise ValueError("Ambiguous support assignment")
            found.add(matches[0])
            mesh.apply_translation([0, -DROP, 0])
        pieces.append(mesh.triangles)
    if found != set(LEGS):
        raise ValueError("Missing support")
    return np.concatenate(pieces)


def scan(triangles, points, *, cull=False):
    """First hit below Y=655 mm. Optionally cull downward-facing surfaces."""
    selected = triangles[triangles[:, :, 1].min(axis=1) <= .655]
    if not len(selected):
        return np.full(len(points), -np.inf)
    basis = selected[:, 1:, :]-selected[:, :1, :]
    matrix = basis[:, :, [0, 2]]
    det = np.linalg.det(matrix)  # XZ winding is opposite to world Y.
    valid = det < -1e-16 if cull else abs(det) > 1e-16
    if not np.any(valid):
        return np.full(len(points), -np.inf)
    base = selected[valid, 0]
    delta = points[:, None, :]-base[:, [0, 2]]
    uv = np.einsum("pti,tij->ptj", delta, np.linalg.inv(matrix[valid]))
    height = base[:, 1]+np.einsum("pti,ti->pt", uv, basis[valid, :, 1])
    mask = (uv.min(axis=2) >= -1e-10) & (uv.sum(axis=2) <= 1+1e-10) & (height <= .655)
    return np.where(mask, height, -np.inf).max(axis=1)


def inspect_scene(scene, maps=None):
    triangles = separate(scene)
    rows = {}
    for label, center in LEGS.items():
        # Reflect the sampling offsets to reduce sensitivity to diagonal alignment.
        positions = np.array([[i+dx, j+dz] for dx, dz in ((.31, .57), (.69, .43))
                              for i in range(12) for j in range(12)])
        points = center+(positions-6)*.005
        hits = scan(triangles, points)
        front = scan(triangles, points, cull=True)
        cap = abs(hits-(.705-DROP)) < .00001
        base = abs(hits+DROP) < .00001
        if maps is not None:
            maps[label] = (positions, cap, base)
        rows[label] = dict(cap=int(cap.sum()), base=int(base.sum()),
                           other=int((np.isfinite(hits) & ~cap & ~base).sum()),
                           missed=int(np.isneginf(hits).sum()),
                           culled_misses=int(np.isneginf(front).sum()),
                           culled_cap=int((abs(front-(.705-DROP))<.00001).sum()),
                           cap_by_offset=cap.reshape(2, -1).sum(axis=1).tolist())
    return rows


def write_scan(path, maps):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 317" role="img" aria-labelledby="title">',
             '<title id="title">Job 400. Downward rays on the four separated supports</title>',
             '<rect width="840" height="317" fill="#f5f8fa"/>',
             '<g font-family="Arial, sans-serif" fill="#183448" font-size="15">',
             '<text x="23" y="29" font-weight="bold">First return after a 100 mm support drop</text>']
    for i, (name, (positions, cap, base)) in enumerate(maps.items()):
        origin = 24+205*i
        lines.append(f'<text x="{origin}" y="61">{name} · {cap.sum()} / {len(cap)} cap hits</text>')
        lines.append(f'<rect x="{origin}" y="75" width="174" height="174" fill="#fff" stroke="#ccd6df"/>')
        for (x,z), on_cap, on_base in zip(positions, cap, base):
            color = "#087967" if on_cap else "#b44816" if on_base else "#273042"
            lines.append(f'<circle cx="{origin+14.5*x:.2f}" cy="{249-14.5*z:.2f}" r="2.75" fill="{color}"/>')
    lines.extend(['<text x="24" y="287" fill="#087967">Cap · 50 mm</text>',
                  '<text x="170" y="287" fill="#b44816">Base · 755 mm</text>',
                  '<text x="408" y="287">Two-sided rays · 60 mm square · +Z up</text>', '</g></svg>'])
    path.write_text("\n".join(lines)+"\n")


def study(root, figure=None):
    reference = json.loads((DOCS/"workcell-web-400-leg-caps.json").read_text())["cases"]
    result = {}
    with ZipFile(DOCS/"bench-controls.zip") as archive:
        for key, name in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"),
                          ("offline_intact", "intact.glb"), ("offline_reassigned", "reassigned.glb")):
            blob = archive.read(name) if key.startswith("offline") else (root/name).read_bytes()
            digest = sha256(blob).hexdigest()
            if digest != reference[key]["sha256"]:
                raise ValueError("Unexpected workbench digest")
            scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False, merge_primitives=True)
            maps = {} if key=="export" and figure else None
            result[key] = dict(sha256=digest, legs=inspect_scene(scene, maps))
            if maps is not None:
                write_scan(figure, maps)
    return dict(schema="daedalus.support_scan.v1", rays_per_foot=288, drop_mm=100,
                start_y_mm=655, pitch_mm=5, cases=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.root, args.figure), indent=2, sort_keys=True, allow_nan=False))
