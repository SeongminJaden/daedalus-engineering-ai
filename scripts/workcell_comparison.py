"""Compare one workcell return to fixed source and shared-mesh controls without service access."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.bushing_inertia_screen import ROOT, ROSTER, screen
from scripts.measure_bushing_probe_tilt import bushing_name
from scripts.select_clearance_mesh import minimum_radius
from scripts.workcell_empty_tray import inspect
from scripts.workcell_instances import load
from scripts.workcell_label_transfer import sample, summarize


def placement_checks(scene, centers):
    pieces = {}
    for mesh in scene.dump():
        key = bushing_name(mesh)
        if key in centers:
            if key in pieces:
                return dict(status="ambiguous_placement", name=key)
            pieces[key] = mesh
    if set(pieces) != set(centers):
        return dict(status="missing_placements", names=sorted(set(centers)-set(pieces)))
    margins, closed = {}, []
    for name, center in centers.items():
        mesh = pieces[name]
        if np.linalg.norm(mesh.bounds.mean(axis=0)-center) > .001:
            return dict(status="registration_review", name=name)
        projected = mesh.triangles[:, :, [0, 2]] - center[[0, 2]]
        margins[name] = 1e6*(minimum_radius(projected)-.00998)
        if screen(mesh)["solid"] is not None:
            closed.append(name)
    return dict(status="measured", closed=len(closed), positive_gaps=sum(g>0 for g in margins.values()),
                closed_and_clear=sum(margins[n] > 0 for n in closed), worst=min(margins, key=margins.get),
                radial_gap_um=margins)


def evaluate(blob, reference, centers):
    scene = load(blob)
    patches = summarize(reference, sample(scene))
    placements = placement_checks(scene, centers)
    floor = None
    if placements["status"] == "measured" and ROSTER.issubset(scene.graph.nodes_geometry):
        floor = sum(r["passed"] for r in inspect(blob)["rings"])
    return dict(sha256=sha256(blob).hexdigest(), bytes=len(blob),
                expanded_triangles=sum(len(scene.geometry[scene.graph[n][1]].faces) for n in scene.graph.nodes_geometry),
                loaded_label_depth_pass=sum(r["both"] for r in patches.values()),
                empty_floor_pass=floor, bushings=placements)


def compare(candidate):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    local = (ROOT/"workcell-reuse-001.glb").read_bytes()
    records = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    control = json.loads((ROOT/"workcell-reuse-001.json").read_bytes())
    if sha256(raw).hexdigest() != records["source"]["sha256"] or sha256(local).hexdigest() != control["sha256"]:
        raise ValueError("Changed workcell controls")
    original = load(raw)
    centers = {name:original.geometry[name].bounds.mean(axis=0) for name in sorted(ROSTER)}
    reference = sample(original)
    return dict(schema="daedalus.workcell_comparison.v1", pin_diameter_mm=19.96, registration_limit_mm=1.,
                loaded_rays=1080, unloaded_rays=3456, bushings=36,
                matches_web_400=sha256(candidate).hexdigest() == records["export"]["sha256"],
                source=evaluate(raw,reference,centers), local=evaluate(local,reference,centers),
                candidate=evaluate(candidate,reference,centers))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    print(json.dumps(compare(parser.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
