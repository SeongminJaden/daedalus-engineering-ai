"""Render sampled, receipt-bound gate contact evidence for a named stationary node."""
import argparse
import io
import json
from pathlib import Path
import struct
from xml.sax.saxutils import escape

import numpy as np
import trimesh

from scripts import measure_gate_box_clearance as boxes
from scripts import review_gate_mesh_contacts as contact
from scripts import review_workcell_gate_return as gate
from scripts import screen_gate_scene_obstructions as bounds

DEFAULT_TIMES = (0., .160, .165, .500)


def sample(blob, node, times):
    if (not 1 <= len(times) <= 8 or not all(np.isfinite(t) and 0 <= t <= 1 for t in times)
            or any(a >= b for a, b in zip(times, times[1:]))):
        raise ValueError("Provide 1–8 increasing finite sample times in the clip")
    moving = gate.read_scene(blob)
    fixed = bounds.stationary_bounds(blob)
    if node not in fixed:
        raise ValueError("Select a stationary geometry node")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    contact.require_moving_boxes(scene)
    triangles, closed = contact.mesh_data(scene, node)
    reference = gate.read_scene(gate.source_blob())
    ref_scene = trimesh.load_scene(io.BytesIO(gate.source_blob()), file_type="glb", process=False)
    ref_mesh = contact.mesh_data(ref_scene, node) if node in ref_scene.graph.nodes_geometry else None
    work = (len(triangles) + (len(ref_mesh[0]) if ref_mesh else 0)) * len(times)
    if work > contact.MAX_TRIANGLE_TESTS:
        raise ValueError("Triangle test budget exceeded")

    def state(pose, data):
        tris, solid = data
        center, half, rotation, _ = pose
        if contact.triangle_box_hit((tris - center) @ rotation, half):
            return "surface_hit"
        if solid:
            return "solid_contains_center" if contact.winding_contains(tris, center) else "separated"
        return "open_mesh_unknown"

    rows = []
    for time in times:
        pose = gate.pose(moving["transfer-gate"], time)
        ref_pose = gate.pose(reference["transfer-gate"], time)
        rows.append(dict(time_s=time, candidate_state=state(pose, (triangles, closed)),
                         reference_state=state(ref_pose, ref_mesh) if ref_mesh else "node_absent",
                         gate=boxes.rectangle(pose).tolist(),
                         reference_gate=boxes.rectangle(ref_pose).tolist(),
                         stationary_bounds=boxes.rectangle(fixed[node]).tolist()))
    return dict(schema="daedalus.gate_return_witness.v1", source_sha256=gate.sha(gate.source_blob()),
                output_sha256=gate.sha(blob), stationary_node=node, triangle_tests=work, frames=rows,
                scope="Sampled gate solid versus stationary triangles. Orange is the stationary world AABB. "
                      "The top view omits height. Surface hits include touching; open-mesh containment is unknown. "
                      "Continuous contact, penetration and service provenance are unverified.")


def bound_sample(receipt, blob, node, times, bundle=None, cloud=None, plan_as_of=None):
    track = receipt.get("track")
    if track == "APP":
        if bundle is None or cloud is None or not plan_as_of:
            raise ValueError("APP requires bundle, cloud and plan-as-of")
        result = gate.review_app(bundle, receipt, cloud, blob, plan_as_of)
        if result["status"] != "declared_bound":
            raise ValueError("APP evidence is not declared bound")
    else:
        gate.bind(receipt, blob, "WEB")
    result = sample(blob, node, times)
    result.update(track=track, run_id=receipt["run_id"], service_provenance_verified=False)
    return result


def render(report):
    rows = report["frames"]
    if not rows or len(rows) > 8:
        raise ValueError("Invalid frame count")
    points = np.array([p for r in rows for key in ("gate", "reference_gate", "stationary_bounds") for p in r[key]])
    low, high = points.min(axis=0), points.max(axis=0)
    span = np.maximum(high - low, 1e-6)
    scale = min(360 / span[0], 190 / span[1])
    height = 105 + ((len(rows) + 1) // 2) * 290 + 36
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}" role="img">',
           '<title>Sampled gate return evidence</title>',
           f'<rect width="880" height="{height}" fill="#f5f6f8"/>',
           '<g font-family="sans-serif" fill="#182536">',
           '<text x="20" y="28" font-size="20" font-weight="bold">Gate return witness</text>',
           f'<text x="20" y="50" font-size="13">Stationary node · {escape(report["stationary_node"])}</text>',
           '<text x="20" y="70" font-size="12">Top view · fixed scale · contact state evaluated in 3D</text>']
    for i, row in enumerate(rows):
        x, y = 15 + (i % 2) * 435, 82 + (i // 2) * 290
        out.append(f'<rect x="{x}" y="{y}" width="425" height="280" rx="7" fill="white" stroke="#d2d8df"/>')
        label = f'{row["time_s"]:.3f} s · {row["candidate_state"]}'
        out.append(f'<text x="{x+12}" y="{y+20}" font-size="14" font-weight="bold">{escape(label)}</text>')
        ref = "Source · " + row["reference_state"]
        out.append(f'<text x="{x+12}" y="{y+38}" font-size="11">{escape(ref)}</text>')
        for key, style in (("stationary_bounds", 'fill="#d45e32" fill-opacity=".22" stroke="#d45e32" stroke-dasharray="4 3"'),
                           ("reference_gate", 'fill="none" stroke="#657589" stroke-dasharray="4 3"'),
                           ("gate", 'fill="#2678b9" fill-opacity=".65" stroke="#2678b9"')):
            coords = " ".join(f"{x+32+(a-low[0])*scale:.3f},{y+52+(high[1]-b)*scale:.3f}" for a, b in row[key])
            out.append(f'<polygon points="{coords}" {style} stroke-width="1.5"/>')
    out.append(f'<text x="20" y="{height-12}" font-size="12">Blue: return gate · gray dashed: source gate · orange dashed: stationary bounds</text>')
    out.append('</g></svg>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--node", required=True)
    p.add_argument("--time", type=float, action="append")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    p.add_argument("--json", action="store_true", help="Print numeric evidence instead of SVG")
    args = p.parse_args()
    report = bound_sample(json.loads(args.receipt.read_bytes()), args.candidate.read_bytes(), args.node,
                          args.time or DEFAULT_TIMES,
                          json.loads(args.bundle.read_bytes()) if args.bundle else None,
                          args.cloud.read_bytes() if args.cloud else None, args.plan_as_of)
    print(json.dumps(report, indent=2, allow_nan=False) if args.json else render(report), end="\n" if args.json else "")
