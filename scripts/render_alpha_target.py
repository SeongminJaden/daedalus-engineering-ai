"""Render one alpha-target GLB with Blender Cycles and an orthographic camera.

blender -b -t 2 -P scripts/render_alpha_target.py -- input.glb output.png
"""
import math
import sys
from pathlib import Path

import bpy

source, destination = map(Path, sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
scene = bpy.context.scene
bpy.ops.object.camera_add(location=(0.5, -2, 0.5), rotation=(math.pi / 2, 0, 0))
scene.camera = bpy.context.object
scene.camera.data.type = "ORTHO"
scene.camera.data.ortho_scale = 1.25
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.render.resolution_x = scene.render.resolution_y = 160
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.filepath = str(destination.resolve())
bpy.ops.render.render(write_still=True)
