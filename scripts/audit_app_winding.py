"""Check face winding and signed volume on a synthetic closed mesh."""
import io
import json

import numpy as np
import trimesh

from scripts.prepare_web_threaded_fixture import digest


def inspect(mesh):
    m = mesh.copy()
    m.merge_vertices(merge_tex=True, merge_norm=True)
    f = np.asarray(m.faces)
    if not len(f) or not np.isfinite(m.vertices).all():
        raise ValueError("Expected finite nonempty mesh")
    edges = np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]))
    canonical = np.sort(edges, axis=1)
    _, inverse, counts = np.unique(canonical, axis=0, return_inverse=True, return_counts=True)
    direction = np.where(edges[:, 0] < edges[:, 1], 1, -1)
    balance = np.bincount(inverse, weights=direction, minlength=len(counts))
    closed = bool(np.all(counts == 2))
    return dict(closed=closed, boundary_edges=int((counts == 1).sum()),
                nonmanifold_edges=int((counts > 2).sum()),
                inconsistent_shared_edges=int(((counts == 2) & (balance != 0)).sum()),
                signed_volume_m3=float(m.volume) if closed else None)


def load(blob):
    return trimesh.load(io.BytesIO(blob), file_type="glb", force="mesh", process=False)


def audit():
    box = trimesh.creation.box(extents=[.04, .06, .08])
    flipped = box.copy()
    flipped.faces[0] = flipped.faces[0, ::-1]
    inverted = box.copy()
    inverted.invert()
    blobs = {n: m.export(file_type="glb") for n,m in
             (("identity", box), ("one_face_flipped", flipped), ("all_faces_inverted", inverted))}
    return dict(schema="daedalus.app_winding_control.v1",
                hashes={n: digest(b) for n,b in blobs.items()},
                controls={n: inspect(load(b)) for n,b in blobs.items()},
                scope="Synthetic closed box GLB controls. Winding consistency and signed volume "
                      "do not establish geometric fidelity or APP behavior.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
