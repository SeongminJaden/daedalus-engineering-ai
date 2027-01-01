"""Rebuild the specular fixture or replay the archived USDZ in Storm."""

import argparse
import os
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from scripts.prepare_animated_slide import encode, parse
from scripts.web_dielectric_carousel import build, inspect_stage

SOURCE = "54b97f599d28a5ef7d709532c4760a20ce831f2c2b6d0bd06bf099e1defc5da1"
EXPORT = "56c50c77bf4f2f45e6cd8a1b7efeaf3b0e3ba41486a4fb69979a663a73125b5b"
CAMERA = """#usda 1.0
(
    subLayers = [@delivery.usdz@]
    metersPerUnit = 1
    upAxis = "Y"
)
def Camera "Check"
{
    token projection = "orthographic"
    float horizontalAperture = 1.6
    float verticalAperture = 1.6
    float2 clippingRange = (0.01, 10)
    double3 xformOp:translate = (0,0,1)
    uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""


def source():
    doc, data = parse(build())
    key = "KHR_materials_specular"
    doc["extensionsUsed"] = [key]
    for material in doc["materials"]:
        material.pop("extensions", None)
        if material["name"] != "high":
            strength = {"low": 0.0, "reference": 0.25}[material["name"]]
            material["extensions"] = {key: {"specularFactor": strength}}
    blob = encode(doc, data)
    if sha256(blob).hexdigest() != SOURCE:
        raise ValueError("Source bytes differ. Check the Trimesh version.")
    return blob


def render(folder, name, indices=()):
    os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
    import cv2

    layer = CAMERA
    if indices:
        layer += 'over "Materials"\n{\n'
        for number, index in enumerate(indices, 38):
            layer += f'over "Material_{number}"\n{{\nover "PreviewSurface"\n{{\nfloat inputs:ior = {index}\n}}\n}}\n'
        layer += "}\n"
    (folder / f"{name}.usda").write_text(layer)
    subprocess.run(
        [
            "usdrecord",
            "-r",
            "Storm",
            "--cam",
            "/Check",
            "--color",
            "disabled",
            "-w",
            "800",
            f"{name}.usda",
            f"{name}.exr",
        ],
        cwd=folder,
        timeout=30,
        check=True,
    )
    image = cv2.imread(str(folder / f"{name}.exr"), cv2.IMREAD_UNCHANGED)
    if image is None or image.shape[:2] != (800, 800) or image.dtype != np.float32:
        raise ValueError("Expected a linear 800 x 800 EXR")
    patches = [(645, 395), (270, 178), (270, 612)]
    blue = np.array([image[y : y + 10, x : x + 10, 0].mean() for x, y in patches])
    print(name, blue)
    return blue


def replay(path):
    data = path.read_bytes()
    if sha256(data).hexdigest() != EXPORT:
        raise ValueError("The material paths apply only to the archived USDZ")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        delivery = folder / "delivery.usdz"
        delivery.write_bytes(data)
        inspect_stage(delivery)
        delivered = render(folder, "delivered")
        # Match F0 at normal incidence only. Reverse the order to test position bias.
        control = render(folder, "control", (1, 11 / 9, 1.5))
        reverse = render(folder, "reverse", (1.5, 11 / 9, 1))
        if not (np.all(np.diff(control) > 0) and np.all(np.diff(reverse) < 0)):
            raise ValueError("The local controls did not reverse the highlight order")
        if not (
            np.all(np.isfinite(delivered)) and np.ptp(delivered) < 0.02 * delivered[1]
        ):
            raise ValueError("The archived highlight spread was not reproduced")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-glb", type=Path)
    mode.add_argument("--usdz", type=Path)
    args = parser.parse_args()
    if args.write_glb:
        blob = source()
        with args.write_glb.open("xb") as output:
            output.write(blob)
    else:
        replay(args.usdz)
