"""Hold the opening normal to each edge at 2 µm before binary32 serialization."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.workcell_seam_edge import ANGLES, EDGES, LAYOUTS, ROOT, TARGET, evaluate, fixture, merge, round_trip, variant

PREVIOUS = "dd5148f99a359f6db1d650913cef6462b3f6607908719982f7b961bd3a577e22"


def inward(triangle):
    a, b, c = triangle[:, [0, 2]]
    edge = b-a
    normal = np.array([-edge[1], edge[0]])
    length = np.linalg.norm(normal)
    if not np.isfinite(triangle).all() or length == 0 or np.dot(normal, c-a) == 0:
        raise ValueError("Degenerate projected triangle")
    return normal * np.sign(np.dot(normal, c-a)) / length


def study():
    raw = (ROOT / "workcell-seam-edge-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS:
        raise ValueError("Unexpected base-X comparison")
    prior = json.loads(raw)
    base, source, _ = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    original = merge(scene)
    results = []
    for face, old in zip(EDGES, prior["results"], strict=True):
        mesh = original.copy()
        faces = mesh.faces.copy()
        faces[[0, face]] = faces[[face, 0]]
        mesh.faces = faces
        control = round_trip(mesh, 0, 0)
        if face != old["source_face"] or sha256(control[0]).hexdigest() != old["pair_sha256"][0]:
            raise ValueError("Unexpected control edge")
        ref = control[1]
        normal = inward(ref.triangles[0])
        center = ref.triangles[0, :2].mean(axis=0)
        ideal = ref.copy()
        ideal.vertices[-3:, [0, 2]] += normal*2e-6
        blob = ideal.export(file_type="glb", include_normals=False)
        saved = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
        if not np.array_equal(saved.faces, ref.faces) or not np.array_equal(saved.vertices[:-3], ref.vertices[:-3]):
            raise ValueError("Change outside isolated face")
        projected = (saved.vertices[-3:] - ref.vertices[-3:])[:, [0, 2]] @ normal * 1e6
        counts = {}
        for label, shifted in (("ideal", ideal), ("decoded", saved)):
            rows = evaluate([ref, shifted], ref.faces, center, ANGLES)
            counts[label] = {name: [r["detections"] for r in rows if r["layout"] == name] for name in LAYOUTS}
        results.append(dict(face=face, inward_xz=normal.tolist(), base_x_normal_um=float(2*normal[0]),
                            decoded_normal_um=projected.tolist(), candidate_sha256=sha256(blob).hexdigest(),
                            detections=counts))
    return dict(schema="daedalus.seam_normal.v1", source_sha256=base["source_sha256"],
                previous_sha256=PREVIOUS, angles_deg=list(ANGLES), results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
