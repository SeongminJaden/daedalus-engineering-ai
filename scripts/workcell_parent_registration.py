"""Recover fixture identities from world-space bounding box centers in unnamed GLBs."""
from hashlib import sha256
from io import BytesIO
import json
import struct

import numpy as np
import trimesh

from scripts.check_workcell_parent import CONTROL, active, inspect_document, manifest
from scripts.workcell_parent_isolation import TARGET, guided_margin_um, variant

GATE_M = .001


def anonymous(blob):
    doc = manifest(blob)
    for group in ("nodes", "meshes"):
        for item in doc[group]:
            item.pop("name", None)
            if "children" in item:
                item["children"].reverse()
    chunk = json.dumps(doc, separators=(",", ":")).encode()
    chunk += b" " * (-len(chunk) % 4)
    rest = blob[20 + struct.unpack_from("<I", blob, 12)[0]:]
    return struct.pack("<4sIII4s", b"glTF", 2, 20+len(chunk)+len(rest), len(chunk), b"JSON") + chunk + rest


def associate(reference, observed):
    if len(reference) != len(observed):
        raise ValueError("Placement count mismatch")
    matches = {}
    for i, center in enumerate(observed):
        candidates = [k for k, point in reference.items() if np.linalg.norm(point-center) <= GATE_M]
        if len(candidates) != 1 or candidates[0] in matches:
            raise ValueError("Unmatched or ambiguous placement")
        matches[candidates[0]] = i
    return matches


def recover(blob, reference):
    saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    instances, centers = [], []
    for node in saved.graph.nodes_geometry:
        matrix, key = saved.graph[node]
        if not np.array_equal(matrix[:3, :3], np.eye(3)):
            raise ValueError("Expected translations only")
        mesh = saved.geometry[key]
        instances.append((mesh, matrix[:3, 3]))
        centers.append(mesh.bounds.mean(axis=0) + matrix[:3, 3])
    matches = associate(reference, centers)
    margins = {}
    for name, i in matches.items():
        mesh, origin = instances[i]
        margins[name] = float(guided_margin_um(mesh, reference[name]-origin, (0., 0.), 9.6))
    return dict(candidate_sha256=sha256(blob).hexdigest(), registered=len(matches),
                blocked=sorted(k for k, v in margins.items() if v <= 0),
                minimum_clearance_um=min(margins.values()),
                maximum_center_error_um=max(float(np.linalg.norm(reference[k]-centers[i]))*1e6
                                            for k, i in matches.items()))


def study():
    raw = CONTROL.read_bytes()
    doc = manifest(raw)
    base = inspect_document(doc)
    source = trimesh.load_scene(BytesIO(raw), file_type="glb", process=False)
    original, = source.geometry.values()
    reference = {name: original.bounds.mean(axis=0) + t for name, (t, _, _) in active(doc).items()}
    results = [dict(shift_um=x, **recover(anonymous(variant(source, TARGET, x, True)), reference))
               for x in (0, 500)]
    return dict(schema="daedalus.parent_registration.v1", source_sha256=base["source_sha256"],
                gate_mm=GATE_M*1000, pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
