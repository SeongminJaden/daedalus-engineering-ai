"""Recover jacket classes from orthographic first hits without selecting named parts."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.workcell_cable_codes import DOCS, NAMES

Z = .103-.009*np.arange(8)
OFFSETS = (-.002, 0., .002)


def face_codes(mesh):
    """Use exact within-file codes for uniform faces. Unknown codes stay unresolved."""
    colors = np.full((len(mesh.faces), 3), -1, dtype=int)
    if mesh.visual.kind == "vertex":
        values = mesh.visual.vertex_colors[mesh.faces]
        same = np.all(values == values[:, :1], axis=(1, 2)) & (values[:, 0, 3] == 255)
        colors[same] = values[same, 0, :3]
    elif mesh.visual.kind == "texture":
        material = mesh.visual.material
        image = getattr(material, "baseColorTexture", None)
        factor = getattr(material, "baseColorFactor", None)
        if image is not None and image.size == (1, 1) and (factor is None or np.all(factor == 255)):
            colors[:] = np.asarray(image.convert("RGB"))[0, 0]
    return colors


def scan(scene, stations):
    """Return the highest Y for each XZ ray. Owner labels are used only after selection."""
    parts, codes, owners = [], [], []
    for name in scene.graph.nodes_geometry:
        pose, key = scene.graph[name]
        mesh = scene.geometry[key]
        tri = trimesh.transform_points(mesh.vertices, pose)[mesh.faces]
        keep = (tri[:, :, 2].max(1)>=Z.min()-.002) & (tri[:, :, 2].min(1)<=Z.max()+.002)
        parts.append(tri[keep])
        codes.append(face_codes(mesh)[keep])
        owners.extend([name]*int(keep.sum()))
    tri = np.concatenate(parts)
    rgb = np.concatenate(codes)
    lo, hi = tri[:, :, 0].min(1), tri[:, :, 0].max(1)
    points = np.zeros((24, 2))
    points[:, 1] = (Z[:, None]+OFFSETS).ravel()
    counts = defaultdict(Counter)
    palette = [set() for _ in Z]
    hits = np.zeros(8, dtype=int)
    missed = ambiguous = unknown = foreign = 0
    for x in stations:
        points[:, 0] = x
        indices = np.flatnonzero((lo<=x) & (hi>=x))
        local = tri[indices]
        basis = local[:, 1:]-local[:, :1]
        matrix = basis[:, :, [0, 2]]
        valid = abs(np.linalg.det(matrix))>1e-16
        indices = indices[valid]
        origin = local[valid, 0]
        delta = points[:, None, :]-origin[:, [0, 2]]
        uv = np.einsum("pti,tij->ptj", delta, np.linalg.inv(matrix[valid]))
        y = origin[:, 1]+np.einsum("pti,ti->pt", uv, basis[valid, :, 1])
        inside = (uv.min(axis=2)>=-1e-10) & (uv.sum(axis=2)<=1+1e-10)
        for i, mask in enumerate(inside):
            strand = i//3
            if not mask.any():
                missed += 1
                continue
            top = indices[mask & (y[i]>=y[i,mask].max()-1e-10)]
            foreign += int(any(owners[t]!=NAMES[strand] for t in top))
            values = {tuple(rgb[t].tolist()) for t in top}
            if len(values)!=1:
                ambiguous += 1
                continue
            color = values.pop()
            if min(color)<0:
                unknown += 1
                continue
            hits[strand] += 1
            palette[strand].add(color)
            counts[color][strand%2] += 1
    return dict(rays=len(stations)*24, resolved_by_strand=hits.tolist(), missed=missed,
                ambiguous=ambiguous, unknown=unknown, unexpected_owner=foreign,
                colors_per_strand=[sorted(colors) for colors in palette],
                best_correct=sum(max(v.values()) for v in counts.values()),
                groups=[dict(rgb=list(k), even=v[0], odd=v[1]) for k,v in sorted(counts.items())])


def study(root):
    refs = json.loads((DOCS/"workcell-web-400-jacket-codes.json").read_text())["cases"]
    result = {}
    with ZipFile(DOCS/"jacket-controls.zip") as z:
        for key, filename in (("source","workcell.glb"),("export","workcell_glb.low.glb"),
                              ("alternating","alternating.glb"),("grouped","grouped.glb")):
            fixture = key in ("alternating","grouped")
            blob = z.read(filename) if fixture else (root/filename).read_bytes()
            digest = sha256(blob).hexdigest()
            if digest != refs[key]["sha256"]:
                raise ValueError("Changed harness input")
            scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
            stations = np.arange(5, 200 if fixture else 1150, 5)/1000
            result[key] = dict(sha256=digest, stations=len(stations), **scan(scene, stations))
    return dict(schema="daedalus.jacket_scan.v1", offsets_m=OFFSETS, first_x_mm=5, step_mm=5, cases=result)


def figure(report):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 388" role="img" aria-labelledby="title">',
             '<title id="title">Base colors sampled along eight cable positions, before and after export</title>',
             '<rect width="800" height="388" fill="#f5f8fa"/>',
             '<g font-family="Arial,sans-serif" font-size="14" fill="#17354b">',
             '<text x="28" y="34" font-size="19" font-weight="bold">Cable color by transverse position</text>',
             '<text x="28" y="73">Z (mm)</text>']
    for i,z in enumerate(Z):
        lines.append(f'<text x="76" y="{102+29*i}" text-anchor="end">{z*1000:.0f}</text>')
    for key,x,label in (("source",105,"Input"),("export",455,"WEB export")):
        row = report["cases"][key]
        lines.append(f'<text x="{x}" y="73">{label} · {row["best_correct"]:,} / {row["rays"]:,} correct at best</text>')
        for i,colors in enumerate(row["colors_per_strand"]):
            rgb, = colors
            if key=="source":
                linear = np.asarray(rgb)/255
                rgb = np.rint(255*np.where(linear<=.0031308, 12.92*linear,
                                           1.055*linear**(1/2.4)-.055)).astype(int)
            fill = "#%02x%02x%02x" % tuple(rgb)
            lines.append(f'<rect x="{x}" y="{88+29*i}" width="310" height="18" rx="4" fill="{fill}"/>')
    lines.append('<text x="28" y="344">Each strip summarizes 687 first hits. Colors show unlit base values in sRGB.</text>')
    lines.append('<text x="28" y="367">The lookup uses color alone to predict the alternating input classes.</text></g></svg>')
    return "\n".join(lines)+"\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    report = study(args.root)
    if args.figure:
        args.figure.write_text(figure(report))
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
