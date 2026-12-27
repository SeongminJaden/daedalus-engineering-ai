"""Locate one sampled camera discrepancy in a pinned workcell and supplied GLB."""
import argparse
import hashlib
import json
from pathlib import Path


from scripts import audit_web_bushing_bank_camera as bank
from scripts import audit_web_bushing_camera as camera
from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import NODES, source_bytes


def select(samples, kind):
    if kind not in ("depth", "visibility"):
        raise ValueError("Unknown witness kind")
    eligible = []
    for row in samples:
        if kind == "depth" and row["depth_error_mm"] is not None:
            eligible.append(row)
        if kind == "visibility" and (row["source_state"] == "visible") != (row["candidate_state"] == "visible"):
            eligible.append(row)
    if not eligible:
        return None
    if kind == "depth":
        return min(eligible, key=lambda r: (-r["depth_error_mm"], r["ray_index"]))
    return min(eligible, key=lambda r: r["ray_index"])


def localize(source_name, candidate, node, view, kind):
    if node not in NODES or view not in camera.VIEWS or kind not in ("depth", "visibility"):
        raise ValueError("Unregistered camera site, view or witness kind")
    if not isinstance(candidate, bytes) or len(candidate) > 256 * 1024 * 1024:
        raise ValueError("Expected bounded GLB bytes")
    source = source_bytes(source_name)
    a, b = bank.geometry(source), bank.geometry(candidate)
    if node not in a["parts"] or node not in b["parts"]:
        raise ValueError("Missing registered bushing")
    vertices = a["parts"][node][0]
    center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    eye = center + camera.VIEWS[view]
    target_a, blockers_a = bank.local(a, node, eye, vertices)
    target_b, blockers_b = bank.local(b, node, eye, b["parts"][node][0])
    samples = []
    for i, (ray, framed) in enumerate(camera.rays(vertices, eye, center)):
        before, d0 = camera.classify(target_a, blockers_a, eye, ray, framed)
        after, d1 = camera.classify(target_b, blockers_b, eye, ray, framed)
        samples.append(dict(ray_index=i, grid_row=i // camera.GRID, grid_column=i % camera.GRID,
                            ray_direction=ray.tolist(), source_state=before, candidate_state=after,
                            source_depth_m=d0, candidate_depth_m=d1,
                            depth_error_mm=abs(d0-d1)*1000 if d0 is not None and d1 is not None else None,
                            source_hit_m=(eye+ray*d0).tolist() if d0 is not None else None,
                            candidate_hit_m=(eye+ray*d1).tolist() if d1 is not None else None))
    witness = select(samples, kind)
    return dict(schema="daedalus.workcell_camera_witness.v1", source=source_name,
                source_sha256=PINS[source_name], candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                node=node, view=view, kind=kind, grid=camera.GRID, eye_m=eye.tolist(),
                status="sampled" if witness else "no_eligible_witness", witness=witness,
                scope="One static source-projected ray grid. Depth is distance along the unit ray. "
                      "No rendering, detector performance or service provenance is established.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=tuple(PINS), default=tuple(PINS)[1])
    p.add_argument("--candidate", type=Path)
    p.add_argument("--control", choices=("identity", "shifted"))
    p.add_argument("--node", choices=NODES, default=NODES[0])
    p.add_argument("--view", choices=tuple(camera.VIEWS), default="axial")
    p.add_argument("--kind", choices=("depth", "visibility"), default="depth")
    args = p.parse_args()
    if bool(args.candidate) == bool(args.control):
        p.error("Provide a candidate or a control")
    if args.control:
        if args.source != tuple(PINS)[1]:
            p.error("Controls use the second pinned source")
        from scripts.review_web_high_detail_receipt import control_candidate
        _, candidate = control_candidate(args.control == "shifted")
    else:
        if args.candidate.stat().st_size > 256 * 1024 * 1024:
            p.error("Candidate exceeds local size limit")
        candidate = args.candidate.read_bytes()
    print(json.dumps(localize(args.source, candidate, args.node, args.view, args.kind),
                     indent=2, allow_nan=False))
