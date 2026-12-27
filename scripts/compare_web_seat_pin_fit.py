"""Measure a fixed fixture-axis pin gauge in the authored WEB seating case."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import audit_web_bushing_bore as gauge
from scripts import check_complex_workcell_bore_resolution as bore
from scripts import prepare_web_bushing_seat_case as case
from scripts.screen_workcell_bushing_support import mesh_at

DEPTHS = (-.2, 0., .2)
PIN_RADIUS_M = gauge.GAUGE_RADIUS_MM / 1000


def ordered_contour(segments):
    """Order unoriented section segments on the same weld grid as the bore check."""
    graph = {}
    for a, b in np.rint(segments/1e-8).astype(np.int64):
        a, b = tuple(a), tuple(b)
        graph.setdefault(a, []).append(b)
        graph.setdefault(b, []).append(a)
    if not graph or any(len(v) != 2 for v in graph.values()):
        raise ValueError("Open or branched inner contour")
    start = next(iter(graph))
    previous, current, visited, ordered = None, start, set(), []
    while current not in visited:
        visited.add(current)
        ordered.append(current)
        a, b = graph[current]
        previous, current = current, b if a == previous else a
    if current != start or len(visited) != len(graph):
        raise ValueError("Disconnected inner contour")
    polygon = np.asarray(ordered, dtype=float)*1e-8
    return polygon, np.roll(polygon, -1, axis=0)


def target(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    return mesh_at(scene, case.BUSHING)


def sections(mesh, axis_center, height):
    center = mesh.bounds.mean(axis=0)
    rows = []
    for depth in DEPTHS:
        origin = axis_center + np.array([0., depth*height, 0.])
        segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], origin)
        try:
            # Validate the inner contour around the mesh's own axis first.
            bore.bore_radius(segments, center[[0, 2]])
            points = np.asarray(segments)[:, :, [0, 2]]
            radii = np.linalg.norm(points-center[[0, 2]], axis=2)
            inner = points[np.all((radii > .0098) & (radii < .0102), axis=1)]
            a, b = (p-axis_center[[0, 2]] for p in ordered_contour(inner))
            angles = np.arctan2(a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0], np.einsum("ij,ij->i", a, b))
            if not np.isclose(abs(angles.sum()), 2*np.pi, atol=1e-6, rtol=0):
                raise ValueError("Fixture axis is outside the resolved bore")
            d = b-a
            t = np.clip(-np.einsum("ij,ij->i", a, d)/np.einsum("ij,ij->i", d, d), 0, 1)
            radius = float(np.linalg.norm(a+t[:, None]*d, axis=1).min())
            rows.append(dict(depth_fraction=depth, status="measured", clearance_um=(radius-PIN_RADIUS_M)*1e6))
        except (ValueError, IndexError, TypeError, FloatingPointError) as exc:
            rows.append(dict(depth_fraction=depth, status="unresolved", reason=str(exc)))
    return rows


def compare(source, supplied):
    if max(len(source), len(supplied)) > 256*1024*1024:
        raise ValueError("GLB exceeds local size limit")
    a, b = target(source), target(supplied)
    center, height = a.bounds.mean(axis=0), float(np.ptp(a.bounds[:, 1]))
    before, after = sections(a, center, height), sections(b, center, height)
    complete = all(r["status"] == "measured" for r in before+after)
    return dict(schema="daedalus.web_seat_pin_fit.v1", source_sha256=case.digest(source),
                supplied_sha256=case.digest(supplied), node=case.BUSHING, axis_center_m=center.tolist(),
                pin_radius_mm=PIN_RADIUS_M*1000, source=before, supplied=after,
                minimum_supplied_clearance_um=min(r["clearance_um"] for r in after) if complete else None,
                status="measured" if complete else "unresolved",
                scope="Fixed source-axis circular gauge at three sections of an upright annular bushing. "
                      "Negative clearance indicates radial interference in the sampled section. "
                      "No continuous insertion, tilt, friction or service result is established.")


def shifted_control(source):
    doc, binary = case.parse(source)
    node, = (n for n in doc["nodes"] if n.get("name") == case.BUSHING)
    node["translation"][0] += .002
    from scripts.prepare_animated_slide import encode
    return encode(doc, binary)


def plan():
    source = case.build()
    return dict(schema="daedalus.web_seat_pin_fit_controls.v1", identity=compare(source, source),
                shifted=compare(source, shifted_control(source)), service_result=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--review", nargs=2, type=Path, metavar=("RECEIPT", "RETURNED"))
    args = p.parse_args()
    if args.review:
        receipt, returned = args.review
        if returned.stat().st_size > 256*1024*1024:
            p.error("Return exceeds local size limit")
        supplied = returned.read_bytes()
        bound = case.review(json.loads(receipt.read_bytes()), supplied)
        result = dict(run_id=bound["run_id"], settings_sha256=bound["settings_sha256"],
                      measurement=compare(case.build(), supplied), service_result=False)
    else:
        result = plan()
    print(json.dumps(result, indent=2, allow_nan=False))
