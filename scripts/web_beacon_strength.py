"""A three-channel optical barrier with matched bright and dim controls."""
from pathlib import Path

import trimesh

from scripts.prepare_animated_slide import encode, parse

EXT = "KHR_materials_emissive_strength"


def build():
    scene = trimesh.Scene()
    for name, x, red in [("pulse", -.04, .2), ("bright", 0., .8), ("dim", .04, .2)]:
        lamp = trimesh.creation.cylinder(radius=.014, height=.006, sections=64)
        lamp.apply_translation([x, 0., 0.])
        lamp.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name=name, baseColorFactor=[0, 0, 0, 255], metallicFactor=0.,
                roughnessFactor=1., emissiveFactor=[red, 0., 0.]))
        scene.add_geometry(lamp, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["extensionsUsed"] = [EXT]
    pulse, = [m for m in doc["materials"] if m["name"] == "pulse"]
    pulse["extensions"] = {EXT: {"emissiveStrength": 4.}}
    return encode(doc, data)


if __name__ == "__main__":
    raw = build()
    doc, _ = parse(raw)
    levels = {}
    for mesh in doc["meshes"]:
        mat = doc["materials"][mesh["primitives"][0]["material"]]
        strength = mat.get("extensions", {}).get(EXT, {}).get("emissiveStrength", 1.)
        levels[mesh["name"]] = mat["emissiveFactor"][0] * strength
    assert levels == {"pulse": .8, "bright": .8, "dim": .2}
    path = Path("artifacts/beta/beacon-strength-001/beacon-strength-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw

    # Optional replay for the registered WEB export with Apple USD tools.
    archive = path.with_suffix(".usdz")
    if archive.exists():
        from hashlib import sha256
        import subprocess
        from tempfile import TemporaryDirectory
        from PIL import Image

        if sha256(archive.read_bytes()).hexdigest() != (
            "f0c6790fead715f4d0e95a7b2ee8d154d95ed054afa49ccddbba886804c221d9"
        ):
            raise ValueError("Check shader paths before replaying another export")
        camera = """#usda 1.0
def Camera "Probe" {
 token projection = "orthographic"
 float horizontalAperture = 1.2
 float verticalAperture = 0.6
 float2 clippingRange = (0.01, 10)
 double3 xformOp:translate = (0, 0, 1)
 uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
        override = """over "Materials" {
 over "Material_38" {
  over "PreviewSurface" {
   color3f inputs:emissiveColor = (0.8, 0, 0)
  }
 }
}
"""
        with TemporaryDirectory() as folder:
            layer = Path(folder) / "view.usda"
            frame = Path(folder) / "view.png"
            for name, edit in [("delivery", ""), ("local override", override)]:
                layer.write_text(camera + edit)
                subprocess.run(["usdrecord", "-r", "Storm", "--sessionLayer", layer,
                                "--camera", "/Probe", "-w", "480", archive, frame],
                               check=True, timeout=30)
                with Image.open(frame) as image:
                    print(name, [image.getpixel((x, 120))[:3] for x in (80, 240, 400)])
