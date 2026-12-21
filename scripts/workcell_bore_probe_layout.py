"""Score overhead probe layouts under fixed-length axial and diagonal translations."""
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_bore_contacts import planes
from scripts.workcell_bore_translation import (
    EDGE_MM, HELD_OUT, NODE, OFFSETS_UM, ROOT, bounds, load, pin_gap, sample, verdict,
)

PARENT_SHA = "1820a16ac0692ed663784eb79cf085565fda45d3c988267da9b5feeeaa8c5324"


def layouts(mesh):
    _, normals, _ = planes(mesh)
    x = np.c_[EDGE_MM, np.zeros(4)] / 1000
    axes = np.vstack((np.eye(2), -np.eye(2)))
    diagonal = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]) / np.sqrt(2)
    return dict(edge_x=x, edge_xz=np.vstack((x, x[:, ::-1])), pin_axes=.00998*axes,
                pin_octagon=.00998*np.vstack((axes, diagonal)), pin_normals=.00998*normals)


def measure(raw, node, parent):
    source, scene = load(raw), load(raw)
    pose, key = source.graph[node]
    center = bounds(source, node).mean(axis=0)[[0, 2]]
    probes = layouts(source.geometry[key])
    offsets = np.vstack(list(probes.values()))
    splits = np.cumsum([len(p) for p in probes.values()])[:-1]
    def heights(candidate):
        z, _ = sample(candidate, points=[(node, *center)], offsets=offsets)
        if not np.isfinite(z).all():
            raise ValueError("Incomplete first hits")
        return z[0]
    reference = heights(source)
    baseline = {(r["axis"], r["offset_um"]): r for r in parent}
    rows = []
    for name, direction in (("X", [1, 0]), ("Z", [0, 1]), ("XZ", [1, 1]), ("X-Z", [1, -1])):
        unit = np.asarray(direction) / np.linalg.norm(direction)
        for offset in ((0, *OFFSETS_UM) if name == "X" else OFFSETS_UM):
            target = pose.copy()
            target[[0, 2], 3] += unit * offset * 1e-6
            scene.graph.update(frame_to=node, matrix=target, geometry=key)
            failed = np.split(abs(heights(scene) - reference) > .0005, splits)
            gap = pin_gap(source, scene, node)
            if name in ("X", "Z"):
                prior = baseline[name, offset]
                if abs(gap-prior["gap_um"]) > 1e-8 or np.flatnonzero(failed[0]).tolist() != prior["failed_indices"]:
                    raise ValueError("Original four-ray control changed")
            counts = {k: int(v.sum()) for k, v in zip(probes, failed, strict=True)}
            rows.append(dict(direction=name, signed_distance_um=offset, gap_um=gap, failed_rays=counts))
    return rows


def study():
    archive = (ROOT / "workcell-bore-translation-v1.json").read_bytes()
    raw = (ROOT / "workcell-reuse-001.glb").read_bytes()
    parent = json.loads(archive)
    if sha256(archive).hexdigest() != PARENT_SHA or sha256(raw).hexdigest() != parent["source_sha256"]:
        raise ValueError("Changed registered inputs")
    cases = {node: measure(raw, node, parent["cases"][node]) for node in (NODE, HELD_OUT)}
    totals = {}
    for group, directions in (("axial", ("X", "Z")), ("diagonal", ("XZ", "X-Z"))):
        rows = [r for values in cases.values() for r in values if r["direction"] in directions and r["signed_distance_um"]]
        totals[group] = {k: dict(Counter(verdict(r["gap_um"], r["failed_rays"][k]) for r in rows))
                         for k in rows[0]["failed_rays"]}
    return dict(schema="daedalus.workcell_bore_probe_layout.v1", parent_sha256=PARENT_SHA,
                source_sha256=parent["source_sha256"], depth_limit_mm=.5, pin_diameter_mm=19.96,
                translated_counts=totals, cases=cases,
                scope="Local shared mesh only. Pin normals require the registered source bore. No camera noise.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
