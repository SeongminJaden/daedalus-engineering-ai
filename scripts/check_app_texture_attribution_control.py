"""Reproduce image and UV attribution on a pinned synthetic APP surface."""
import io
import json

from PIL import Image
import trimesh

from scripts.analyze_app_texture_attribution import analyze, classify
from scripts.audit_app_spatial_texture import compare
from scripts.audit_app_stress_texture import reference

CASE = "surface-128-512.glb"


def audit():
    source = reference(CASE)
    image_scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    material = next(iter(image_scene.geometry.values())).visual.material
    material.baseColorTexture = material.baseColorTexture.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    mapping_scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    mesh = next(iter(mapping_scene.geometry.values()))
    mesh.visual.uv[:, 0] = 1-mesh.visual.uv[:, 0]
    return dict(schema="daedalus.app_texture_attribution_controls.v1",
                identity=analyze(compare(CASE, source, 2)),
                image_flip=analyze(compare(CASE, image_scene.export(file_type="glb"), 2)),
                uv_flip=analyze(compare(CASE, mapping_scene.export(file_type="glb"), 2)),
                synthetic_cancellation=classify([30, 0, 0], [-30, 0, 0], 2),
                scope="Local synthetic controls only. Flips are separate interventions; "
                      "the cancellation example is an algebraic test, not a service observation.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
