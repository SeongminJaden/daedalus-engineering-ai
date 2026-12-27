"""Measure grid-phase sensitivity of one registered workcell camera witness."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from scripts import audit_web_bushing_bank_camera as bank
from scripts import audit_web_bushing_camera as camera
from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import NODES, source_bytes

GRIDS = ((7, (.5, .5)), (7, (.25, .75)), (7, (.75, .25)), (14, (.5, .5)))


def audit(source_name, candidate, node, view, cap_mm):
    if node not in NODES or view not in camera.VIEWS:
        raise ValueError("Unregistered site or view")
    if type(cap_mm) not in (int, float) or not math.isfinite(cap_mm) or cap_mm < 0:
        raise ValueError("Finite nonnegative depth cap required")
    if not isinstance(candidate, bytes) or len(candidate) > 256 * 1024 * 1024:
        raise ValueError("Expected bounded GLB bytes")
    source = source_bytes(source_name)
    a, b = bank.geometry(source), bank.geometry(candidate)
    if node not in a["parts"] or node not in b["parts"]:
        raise ValueError("Missing registered bushing")
    vertices = a["parts"][node][0]
    center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    eye = center + camera.VIEWS[view]
    ta, ba = bank.local(a, node, eye, vertices)
    tb, bb = bank.local(b, node, eye, b["parts"][node][0])
    rows = []
    for size, phase in GRIDS:
        transitions, paired, exceeded, worst = {}, 0, 0, None
        for index, (ray, framed) in enumerate(camera.rays(vertices, eye, center, size, phase)):
            before, d0 = camera.classify(ta, ba, eye, ray, framed)
            after, d1 = camera.classify(tb, bb, eye, ray, framed)
            key = before + "_to_" + after
            transitions[key] = transitions.get(key, 0) + 1
            if d0 is None or d1 is None:
                continue
            error = abs(d0 - d1) * 1000
            paired += 1
            exceeded += int(error > cap_mm)
            if worst is None or error > worst["depth_error_mm"]:
                worst = dict(ray_index=index, ray_direction=ray.tolist(), source_depth_m=d0,
                             candidate_depth_m=d1, depth_error_mm=error)
        rows.append(dict(size=size, phase=list(phase), rays=size*size, transitions=transitions,
                         paired_visible=paired, depth_exceedances=exceeded, worst=worst))
    return dict(schema="daedalus.workcell_camera_sampling.v1", source_sha256=PINS[source_name],
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), node=node, view=view,
                cap_mm=cap_mm, rows=rows, scope="Static source-projected ray grids on one site. "
                "Grid phases and density are sensitivity controls, not independent images or "
                "a continuous visibility guarantee.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=tuple(PINS), default=tuple(PINS)[1])
    p.add_argument("--candidate", type=Path)
    p.add_argument("--control", choices=("identity", "shifted"))
    p.add_argument("--node", choices=NODES, default=NODES[0])
    p.add_argument("--view", choices=tuple(camera.VIEWS), default="axial")
    p.add_argument("--max-depth-error-mm", required=True, type=float)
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
    print(json.dumps(audit(args.source, candidate, args.node, args.view, args.max_depth_error_mm),
                     indent=2, allow_nan=False))
