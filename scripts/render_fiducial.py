"""Render the 80 mm marker at six ranges with a fixed 400 px focal length.

blender -b -t 2 --python-exit-code 1 -P scripts/render_fiducial.py -- tag17.glb views
"""
import argparse
import math
from pathlib import Path
import sys

import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("directory", type=Path)
parser.add_argument("--overhead", type=float, nargs=3, metavar=("X", "Y", "Z"),
                    help="Aim down glTF -Y at the marker centre in metres, with image up along -Z")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
source, directory = args.source, args.directory
directory.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Uniform illumination")
scene.world.color = (1, 1, 1)
scene.view_settings.view_transform = "Standard"
bpy.ops.object.camera_add(location=(0.05, -1, 0.05), rotation=(math.pi / 2, 0, 0))
camera = bpy.context.object
scene.camera = camera
camera.data.sensor_fit = "HORIZONTAL"
camera.data.sensor_width = 32
camera.data.lens = 50
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 256
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
for width in (128, 64, 48, 32, 24, 16):
    distance = 400 * 0.08 / width
    if args.overhead is None:
        camera.location.y = -distance
    else:
        x, y, z = args.overhead
        camera.rotation_euler = (0, 0, 0)
        camera.location = (x, -z, y + distance)
    scene.render.filepath = str(directory.resolve() / f"tag-{width}.png")
    bpy.ops.render.render(write_still=True)
