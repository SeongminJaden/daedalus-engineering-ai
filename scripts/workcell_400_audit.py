"""Audit source and archived visual axes without a service run or physics engine."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_bore_entry import CONTACT_SHA256, ROOT, ROSTER, load, planes, study as entry
from scripts.workcell_collision_layer import bushing_name
from scripts.workcell_diagonal_entry import read

JOB = "18381fa8faab6c981e8c4598bd87551ac6807d85c050a77dad09df6c3ed4d5a0"
DEPTH = "e93dbf881ebc009b302d5b37864254033b71fc3e8a0ab4f11ca0c2c636e2f976"


def audit(visual=None):
    job = json.loads(read("workcell-web-400.json", JOB))["geometry"]
    contacts = json.loads(read("workcell-bore-contacts-v1.json", CONTACT_SHA256))
    depths = json.loads(read("workcell-bore-entry-v1.json", DEPTH))
    if contacts["visual_sha256"] != job["export"]["sha256"] or depths != entry():
        raise ValueError("Visual identity or depth replay changed")
    source = load(read("complex-workcell-001.glb", job["source"]["sha256"]))
    layer = load(read("workcell-bushing-collision-v1.glb", contacts["collision_sha256"]))
    read("workcell-bore-v1.xml", contacts["xml_sha256"])
    origin, normals, support = planes(next(iter(layer.geometry.values())))
    centers = {"source": {name: source.geometry[name].bounds.mean(axis=0) for name in ROSTER}}
    if visual is not None:
        scene = load(read(Path(visual).resolve(), contacts["visual_sha256"]))
        centers["visual"] = {bushing_name(m): m.bounds.mean(axis=0) for m in scene.dump()}
    report = {}
    for kind in ("source", "visual"):
        rows = [c for c in contacts["cases"] if c["axis"] == kind]
        if len(rows) != len(ROSTER) or {r["name"] for r in rows} != ROSTER:
            raise ValueError("Missing or repeated site")
        gaps = []
        for row in rows:
            name = row["name"]
            offset = np.array(row["offset_xz_m"])
            if kind in centers:
                pose, _ = layer.graph[name]
                measured = centers[kind][name][[0,2]] - pose[[0,2],3] - origin
                np.testing.assert_allclose(measured, offset, atol=1e-12, rtol=0)
            gap = (min(support - normals @ offset) - .00998)*1e6
            if abs(gap-row["gap_um"]) > 1e-6 or (gap <= 0) != bool(row["contacts"]):
                raise ValueError("Facet and archived contact results differ")
            gaps.append(float(gap))
        report[kind] = dict(axis_source="GLB" if kind in centers else "archive",
                            blocked=sum(g <= 0 for g in gaps), gap_um=[min(gaps), max(gaps)],
                            entry=depths["counts"][kind])
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visual", type=Path)
    print(json.dumps(audit(parser.parse_args().visual), indent=2, allow_nan=False))
