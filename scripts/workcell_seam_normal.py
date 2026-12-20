"""Hold the opening normal to each edge at 2 µm before binary32 serialization."""
import argparse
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


def controls_for_edges():
    raw = (ROOT / "workcell-seam-edge-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PREVIOUS:
        raise ValueError("Unexpected base-X comparison")
    prior = json.loads(raw)
    base, source, _ = fixture()
    scene = trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False)
    original = merge(scene)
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
        yield base, face, ref, normal, center


def opening(ref, normal, width_um):
    if not np.isfinite(width_um) or width_um < 0:
        raise ValueError("Expected a finite nonnegative width")
    ideal = ref.copy()
    ideal.vertices[-3:, [0, 2]] += normal*(width_um*1e-6)
    blob = ideal.export(file_type="glb", include_normals=False)
    saved = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
    if not np.array_equal(saved.faces, ref.faces) or not np.array_equal(saved.vertices[:-3], ref.vertices[:-3]):
        raise ValueError("Change outside isolated face")
    projected = (saved.vertices[-3:] - ref.vertices[-3:])[:, [0, 2]] @ normal * 1e6
    return ideal, blob, saved, projected


def study(*, normal_scan=False):
    if normal_scan:
        archived = (ROOT / "workcell-seam-normal-v1.json").read_bytes()
        baseline = sha256(archived).hexdigest()
        if baseline != "25d6b3cdf56c24641aeebfdf2ed20708a951e3e294cc7d19d891361617308879":
            raise ValueError("Unexpected normal opening controls")
        controls = {row["face"]: row for row in json.loads(archived)["results"]}
    results = []
    for base, face, ref, normal, center in controls_for_edges():
        ideal, blob, saved, projected = opening(ref, normal, 2)
        if normal_scan:
            if sha256(blob).hexdigest() != controls[face]["candidate_sha256"]:
                raise ValueError("Different patch geometry")
            rows = evaluate([ref, saved], ref.faces, center, ANGLES, scan_xz=normal)
            results.append(dict(face=face, scan_xz=normal.tolist(), candidate_sha256=sha256(blob).hexdigest(),
                                rows=rows))
            continue
        counts = {}
        for label, shifted in (("ideal", ideal), ("decoded", saved)):
            rows = evaluate([ref, shifted], ref.faces, center, ANGLES)
            counts[label] = {name: [r["detections"] for r in rows if r["layout"] == name] for name in LAYOUTS}
        results.append(dict(face=face, inward_xz=normal.tolist(), base_x_normal_um=float(2*normal[0]),
                            decoded_normal_um=projected.tolist(), candidate_sha256=sha256(blob).hexdigest(),
                            detections=counts))
    if normal_scan:
        from scripts.workcell_seam_roll import SHIFTS
        return dict(schema="daedalus.seam_normal_scan.v1", previous_sha256=baseline,
                    projected_shifts_um=list(SHIFTS), results=results)
    return dict(schema="daedalus.seam_normal.v1", source_sha256=base["source_sha256"],
                previous_sha256=PREVIOUS, angles_deg=list(ANGLES), results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--normal-scan", action="store_true", help="Translate the camera along the edge normal")
    report = study(normal_scan=parser.parse_args().normal_scan)
    print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
