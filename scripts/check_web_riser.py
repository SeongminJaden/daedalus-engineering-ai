"""Run with Python, NumPy, Pillow and Apple usdrecord beside the original USDZ."""

from hashlib import sha256
from pathlib import Path
import subprocess, tempfile
import numpy as np
from PIL import Image

src = Path("riser-001.usdz")
assert (
    sha256(src.read_bytes()).hexdigest()
    == "17c04355a26dfcb25a958c0b4c327b2caa7a71c9c5763226a1de1bf45f061da6"
)
frames = []
with tempfile.TemporaryDirectory() as folder:
    p = Path(folder) / "camera.usda"
    for fix in (False, True):
        layer = """#usda 1.0
def Camera "Probe" {
 token projection = "orthographic"
 float horizontalAperture = 2.4
 float verticalAperture = 1.6
 float2 clippingRange = (0.01,10)
 double3 xformOp:translate = (0,0,1)
 uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
        if fix:
            layer += 'over "Materials" {\n'
            for i, x in [(38, 0.5), (39, 0)]:
                layer += (
                    'over "Material_%d" {\n over "Transform2d_diffuse" {\n float inputs:rotation = -90\n float2 inputs:translation = (%s,1)\n }\n}\n'
                    % (i, x)
                )
            layer += "}\n"
        p.write_text(layer)
        out = p.with_suffix(".png")
        subprocess.run(
            [
                "usdrecord",
                "--sessionLayer",
                str(p),
                "--camera",
                "Probe",
                "--imageWidth",
                "480",
                str(src),
                str(out),
            ],
            check=True,
            timeout=6,
        )
        a = np.array(Image.open(out))
        frames.append(a)
        masks = []
        for x in (80, 240, 400):
            b = a[32:288, x - 64 : x + 64, :3]
            mask = b[:, :, 0] > b[:, :, 2]
            masks.append(mask)
            print(
                fix,
                x,
                mask.sum(),
                mask[:128].sum(),
                mask[128:].sum(),
                np.where(mask)[0].mean(),
            )
        print([np.sum(m != masks[-1]) for m in masks])
        if fix:
            assert all(np.array_equal(m, masks[-1]) for m in masks)
        else:
            assert [np.sum(m != masks[-1]) for m in masks] == [4728, 896, 0]
with open("riser-comparison.png", "xb") as stream:
    Image.fromarray(np.vstack(frames)).save(stream, format="PNG")
