"""Generate a four-sphere metallic/roughness control and inspect its material assignments."""
import argparse
import hashlib
import io
import json
from pathlib import Path

from PIL import Image
import trimesh


def build():
    scene = trimesh.Scene()
    texture = Image.new("RGB", (32, 32), (160, 160, 160))
    for index, (metallic, roughness) in enumerate(((0, .15), (0, .8), (1, .15), (1, .8))):
        sphere = trimesh.creation.icosphere(subdivisions=3, radius=.04)
        material = trimesh.visual.material.PBRMaterial(
            baseColorTexture=texture, metallicFactor=float(metallic), roughnessFactor=roughness)
        uv = sphere.vertices[:, :2] / .08 + .5
        sphere.visual = trimesh.visual.texture.TextureVisuals(uv=uv, material=material)
        sphere.apply_translation([index * .1, 0, 0])
        scene.add_geometry(sphere, node_name=f"sphere_{index}", geom_name=f"sphere_{index}")
    return scene.export(file_type="glb", include_normals=True)


def measure(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    records = []
    for part in scene.dump():
        material = getattr(part.visual, "material", None)
        records.append(dict(
            x_bounds_mm=(part.bounds[:, 0] * 1000).tolist(),
            faces=len(part.faces),
            metallic_factor=getattr(material, "metallicFactor", None),
            roughness_factor=getattr(material, "roughnessFactor", None),
            has_metallic_roughness_map=getattr(material, "metallicRoughnessTexture", None) is not None,
        ))
    return dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                primitives=sorted(records, key=lambda item: item["x_bounds_mm"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--measure", type=Path)
    args = parser.parse_args()
    if args.output:
        args.output.write_bytes(build())
    print(json.dumps(measure((args.output or args.measure).read_bytes()), indent=2))
