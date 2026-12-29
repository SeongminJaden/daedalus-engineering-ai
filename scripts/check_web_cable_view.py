"""Measure alternating cable order and visible separation independently."""
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from scripts.check_workcell_usdz_pin import OUTPUT


def score(image, threshold):
    red, green, blue = np.asarray(image, dtype=int)[:, :, :3].transpose(2, 0, 1)
    classes = np.where(red-blue > threshold, 1, np.where(green-red > threshold, 2, 0))
    width = classes.shape[1]
    columns = classes.T[round(.05*width):round(.95*width)]
    ordered = separated = 0
    for line in columns:
        runs = line[np.r_[True, np.diff(line) != 0]]
        ordered += runs[runs != 0].tolist() == [1, 2]*4
        separated += runs.tolist() == [0] + [1, 0, 2, 0]*4
    return len(columns), ordered, separated


def check(archive, out):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != OUTPUT:
        raise ValueError('Expected the archived packed workcell USDZ')
    out.mkdir(exist_ok=False)
    layer = out / 'camera.usda'
    layer.write_text('''#usda 1.0
def Camera "Probe" {
    token projection = "orthographic"
    float horizontalAperture = 11.5
    float verticalAperture = 1
    float2 clippingRange = (0.01, 10)
    double3 xformOp:translate = (0.575, 1.5, 0.0715)
    float xformOp:rotateX = -90
    uniform token[] xformOpOrder = ["xformOp:translate", "xformOp:rotateX"]
}
''')
    for width in (1150, 575, 383, 288):
        frame = out / f'cable-{width}.png'
        subprocess.run(['usdrecord', '-r', 'Storm', '--sessionLayer', str(layer),
                        '--camera', '/Probe', '-w', str(width), str(archive), str(frame)],
                       check=True, timeout=20)
        with Image.open(frame) as image:
            for threshold in (15, 20, 25):
                print(image.size, threshold, *score(image, threshold))


if __name__ == '__main__':
    check(Path(sys.argv[1]), Path(sys.argv[2]))
