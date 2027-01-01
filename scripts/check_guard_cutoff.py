"""Reproduce a zero-cutoff inspection strip and check the archived Storm readout."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from scripts.web_guard_mask import build, encode, parse, readout


def source():
    doc, binary = parse(build())
    for mat in doc['materials']:
        if mat.get('alphaMode') == 'MASK':
            mat['pbrMetallicRoughness']['baseColorFactor'][3] = 1.
            mat['alphaCutoff'] = .8 if mat['name'] == 'unit' else 0.
    return encode(doc, binary)


def replay(archive, out):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != '587d5e8ee464f82b56490f23379307dd7b0769a24035b22b0352c551cd9fc795':
        raise ValueError('Inspect material paths before replaying a different delivery')
    out.mkdir(exist_ok=False)
    with ZipFile(archive) as package:
        rgba = np.array(Image.open(io.BytesIO(package.read('textures/Texture_36_false.png'))))
    print('Original first band', rgba[32, 32])
    rgba[rgba[:, :, 3] == 0, :3] = [245, 120, 25]
    Image.fromarray(rgba).save(out / 'restored.png')
    camera = """#usda 1.0
def Camera "Probe" {
    token projection = "orthographic"
    float horizontalAperture = 3.2
    float verticalAperture = 1.6
    float2 clippingRange = (0.01, 10)
    double3 xformOp:translate = (0, 0, 1)
    uniform token[] xformOpOrder = ["xformOp:translate"]
}
"""
    change = """over "Materials" {
    over "Material_41" {
        over "Texture_36_diffuse" {
            asset inputs:file = @restored.png@
        }
    }
}
"""
    for label, edit in [('delivery', ''), ('control', change)]:
        layer = out / (label + '.usda')
        frame = out / (label + '.png')
        layer.write_text(camera + edit)
        subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', layer,
                        '--camera', '/Probe', '-w', '640', archive, frame], check=True, timeout=20)
        rgb = np.array(Image.open(frame).convert('RGB'))[80::160, 80::160]
        print(label, rgb.tolist())


if __name__ == '__main__':
    raw = source()
    print(hashlib.sha256(raw).hexdigest(), readout(raw))
    if len(sys.argv) == 2:
        with Path(sys.argv[1]).open('xb') as target:
            target.write(raw)
    else:
        replay(Path(sys.argv[1]), Path(sys.argv[2]))
