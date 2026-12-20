"""Evaluate the existing exposure patterns on intermediate rolls and a second seam."""
from hashlib import sha256
from io import BytesIO
import json

import trimesh

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_roll import LAYOUTS, SHIFTS, evaluate
from scripts.workcell_seam_translation import TARGET, fixture, merge, round_trip, variant

PRIOR = "a78e0b853ee01dc811220e0586064d54265aab5f0b29c2abf5877caad18b5995"
ANGLES = (22.5, 67.5, 112.5, 157.5)
EDGES = (0, 384)


def study():
    raw = (ROOT / "workcell-seam-roll-v1.json").read_bytes()
    previous = json.loads(raw)
    if (sha256(raw).hexdigest() != PRIOR or list(SHIFTS) != previous["center_shifts_um"]
            or json.loads(json.dumps(LAYOUTS)) != previous["offsets_pixels"]):
        raise ValueError("Expected the original layouts and scan positions")
    base, source, _ = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    original = merge(scene)
    results = []
    for edge in EDGES:
        mesh = original.copy()
        faces = mesh.faces.copy()
        faces[[0, edge]] = faces[[edge, 0]]
        mesh.faces = faces
        pair = [round_trip(mesh, 0, gap) for gap in (0, 2)]
        control = pair[0][1]
        center = control.triangles[0, :2].mean(axis=0)
        rows = evaluate([m for _, m, _ in pair], control.faces, center, ANGLES)
        counts = {name: sum(r["detections"] for r in rows if r["layout"] == name) for name in LAYOUTS}
        results.append(dict(source_face=edge, center_xz_m=center[[0, 2]].tolist(),
                            pair_sha256=[sha256(p[0]).hexdigest() for p in pair], counts=counts, rows=rows))
    return dict(schema="daedalus.seam_edge.v1", source_sha256=base["source_sha256"],
                prior_sha256=PRIOR, positions_per_layout=len(SHIFTS)*len(ANGLES), results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
