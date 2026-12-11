"""Render a row of four spheres under one directional light in Blender Cycles.

blender -b -t 2 --python-exit-code 1 -P scripts/render_material_spheres.py -- spheres.glb view.png
"""
import math
from pathlib import Path
import sys

import bpy

source, destination = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
scene = bpy.context.scene
bpy.ops.object.camera_add(location=(.15, -1, 0), rotation=(math.pi / 2, 0, 0))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = .4
bpy.ops.object.light_add(type="SUN", rotation=(math.radians(60), 0, 0))
sun = bpy.context.object.data
sun.energy = 2
sun.angle = math.radians(8)
scene.view_settings.view_transform = "Standard"
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 32
scene.cycles.use_denoising = False
scene.render.resolution_x = 512
scene.render.resolution_y = 128
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(destination.resolve())
bpy.ops.render.render(write_still=True)
