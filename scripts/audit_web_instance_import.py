"""Check the exported scene through an independent trimesh GLB importer."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances


def load(blob):
    return trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)


def texture_digest(mesh):
    image = getattr(getattr(mesh.visual, "material", None), "baseColorTexture", None)
    if image is None:
        raise ValueError("Missing decoded base-color texture")
    rgb = image.convert("RGBA")
    return hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()


def compare(base, candidate):
    a, b = load(base), load(candidate)
    if set(a.graph.nodes_geometry) != set(b.graph.nodes_geometry):
        raise ValueError("Imported scene roster changed")
    rows, am, bm = [], set(), set()
    for name in bank.bank.NAMES[:12]:
        ta, ga = a.graph[name]
        tb, gb = b.graph[name]
        am.add(ga)
        bm.add(gb)
        ma, mb = a.geometry[ga], b.geometry[gb]
        if ma.vertices.shape != mb.vertices.shape or not np.array_equal(ma.faces, mb.faces):
            raise ValueError("Imported topology changed")
        ua, ub = np.asarray(ma.visual.uv), np.asarray(mb.visual.uv)
        if ua.shape != ub.shape or ua.shape != (len(ma.vertices), 2):
            raise ValueError("Imported UV layout changed")
        if texture_digest(ma) != texture_digest(mb):
            raise ValueError("Imported texture changed")
        va = trimesh.transform_points(ma.vertices, ta)
        vb = trimesh.transform_points(mb.vertices, tb)
        rows.append(dict(node=name, max_world_vertex_error_m=float(np.linalg.norm(va-vb, axis=1).max()),
                         max_uv_error=float(np.abs(ua-ub).max()), texture_sha256=texture_digest(ma)))
    return dict(source_target_meshes=len(am), candidate_target_meshes=len(bm), rows=rows)


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    candidate, _ = instances.instance(base)
    return dict(schema="daedalus.web_instance_import.v1", source_sha256=manifest["glb_sha256"],
                base_sha256=hashlib.sha256(base).hexdigest(), candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                importer="trimesh", scope="Independent static GLB import of target geometry, UVs and "
                "decoded base-color images. The importer does not validate animation playback or WEB behavior.",
                **compare(base, candidate))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
