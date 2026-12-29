"""Measure the warning pattern on a Greneta USDZ using Apple USD Tools and Storm."""
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image


def check(archive, out):
    out.mkdir(exist_ok=False)
    results = {}
    for view, z, rotation, restore in [('Front', 2, 0, False), ('Rear', -2, 180, False),
                                       ('Rear-restored', -2, 180, True)]:
        layer = out / (view + '.usda')
        frame = out / (view + '.png')
        camera = f'''#usda 1.0
def Camera "Probe" {{
    token projection = "orthographic"
    float horizontalAperture = 10
    float verticalAperture = 3
    float2 clippingRange = (0.01, 10)
    double3 xformOp:translate = (0, 1, {z})
    float xformOp:rotateY = {rotation}
    uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateY"]
}}
'''
        override = 'uniform bool doubleSided = true'
        for name in reversed('Root Scenes Scene Object warning Geometry'.split()):
            override = f'over "{name}" {{\n{override}\n}}'
        layer.write_text(camera + (override + '\n' if restore else ''))
        subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', str(layer),
                        '--camera', '/Probe', '-w', '1000', str(archive), str(frame)],
                       check=True, timeout=20)
        with Image.open(frame) as image:
            rgba = np.asarray(image.convert('RGBA'))
        if rgba.shape != (300, 1000, 4):
            raise ValueError('Unexpected camera dimensions')
        left, right = (rgba[80:220, x:x+300] for x in (110, 590))
        results[view] = (left, right) if z > 0 else (right[:, ::-1], left[:, ::-1])
        print(view, 'warning/control red > 120, opaque pixels',
              [(int((a[:, :, 0] > 120).sum()), int((a[:, :, 3] == 255).sum()))
               for a in results[view]])
    front, control = results['Front']
    rear, single = results['Rear']
    fixed, unchanged = results['Rear-restored']
    if not (np.array_equal(control[:, :, 0] > 120, front[:, :, 0] > 120) and np.array_equal(single, unchanged)
            and (front[:, :, 0] > 120).any() and not (single[:, :, 0] > 120).any()):
        raise ValueError('Front or one-sided control failed. Check camera and lighting.')
    for label, image in [('rear', rear), ('restored', fixed)]:
        print(label, 'pixels differing from front', int((front != image).any(axis=2).sum()))


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
