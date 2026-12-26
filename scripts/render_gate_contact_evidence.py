"""Render a local top-view contact witness for the synthetic gate obstruction."""
import argparse
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import trimesh

from scripts import measure_gate_box_clearance as boxes
from scripts import review_gate_mesh_contacts as contact
from scripts import review_workcell_gate_return as gate
from scripts import screen_gate_scene_obstructions as bounds

TIMES = (0., .160, .165, .500)


def frames(blob, times=TIMES):
    if not times or len(times) > 12 or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times):
        raise ValueError("Provide 1–12 finite times within the clip")
    moving = gate.read_scene(blob)
    fixed = bounds.stationary_bounds(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    contact.require_moving_boxes(scene)
    triangles, _ = contact.mesh_data(scene, "synthetic-obstruction")
    rows = []
    for time in times:
        pose = gate.pose(moving["transfer-gate"], time)
        center, half, rotation, _ = pose
        hit = contact.triangle_box_hit((triangles - center) @ rotation, half)
        rows.append(dict(time_s=time, surface_hit=hit,
                         gate=boxes.rectangle(pose).tolist(),
                         pivot=boxes.rectangle(fixed["transfer-pivot"]).tolist(),
                         obstruction=boxes.rectangle(fixed["synthetic-obstruction"]).tolist()))
    return rows


def render(blob, times=TIMES):
    rows = frames(blob, times)
    if len(rows) != 4:
        raise ValueError("The evidence plate requires four frames")
    # A fixed equal-scale X/Z projection allows direct comparison across frames.
    scale, xmin, zmax = 1120., 1.74, .05
    width, height = 840, 760
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">',
           '<title>Sampled gate contact with a synthetic obstruction</title>',
           '<rect width="840" height="760" fill="#f5f6f8"/>',
           '<g font-family="sans-serif" fill="#182536">',
           '<text x="24" y="30" font-size="20" font-weight="bold">Gate contact witness</text>',
           '<text x="24" y="52" font-size="13">Top view · obstruction triangles against the moving gate solid</text>']
    colors = dict(gate="#2678b9", pivot="#758397", obstruction="#d45e32")
    for i, row in enumerate(rows):
        x, y = 20 + (i % 2) * 410, 70 + (i // 2) * 330
        out.append(f'<rect x="{x}" y="{y}" width="400" height="320" rx="8" fill="white" stroke="#d2d8df"/>')
        label = "obstruction hit" if row["surface_hit"] else "no obstruction hit"
        out.append(f'<text x="{x+14}" y="{y+24}" font-size="15" font-weight="bold">{row["time_s"]:.3f} s · {label}</text>')
        ox, oy = x + 65, y + 35
        for name in ("pivot", "obstruction", "gate"):
            points = " ".join(f"{ox+(a-xmin)*scale:.3f},{oy+(zmax-b)*scale:.3f}" for a,b in row[name])
            out.append(f'<polygon points="{points}" fill="{colors[name]}" fill-opacity=".65" stroke="{colors[name]}" stroke-width="1.5"/>')
        out.append(f'<text x="{x+14}" y="{y+310}" font-size="11">X/Z projection · fixed scale</text>')
    for i, name in enumerate(colors):
        x = 24 + i * 155
        out.append(f'<rect x="{x}" y="738" width="12" height="12" fill="{colors[name]}"/>'
                   f'<text x="{x+18}" y="748" font-size="12">{escape(name)}</text>')
    out.append('</g></svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames", action="store_true", help="Print numeric frame evidence instead of SVG")
    args = p.parse_args()
    blob = bounds.obstruction_control()
    if args.frames:
        print(json.dumps(dict(schema="daedalus.gate_contact_witness.v1", synthetic=True,
                              source_sha256=gate.sha(gate.source_blob()), output_sha256=gate.sha(blob),
                              frames=frames(blob), scope="Sampled surface hits, not penetration or continuous collision."),
                         indent=2, allow_nan=False))
    else:
        print(render(blob), end="")
