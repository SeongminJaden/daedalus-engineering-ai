"""Replay the slide GLB in Blender, measuring world bounds at three frame times.

blender -b -t 2 --python-exit-code 1 -P scripts/replay_animated_slide.py -- input.glb output.json
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector


def run(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.render.fps_base = 1.
    bpy.ops.import_scene.gltf(filepath=str(path.resolve()))
    objects = {obj.name: obj for obj in scene.objects if obj.type == "MESH"}
    result = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), blender=bpy.app.version_string,
                  fps=24, objects=sorted(objects), samples=[])
    if set(objects) != {"carriage", "stop"}:
        result["status"] = "unresolved object correspondence"
        return result
    for t in (0., .5, 1.):
        scene.frame_set(int(t * 24))
        bounds = {}
        for name, obj in objects.items():
            evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            points = [evaluated.matrix_world @ Vector(p) for p in evaluated.bound_box]
            bounds[name] = [[min(p[i] for p in points), max(p[i] for p in points)] for i in range(3)]
        a, b = bounds["carriage"], bounds["stop"]
        overlaps = [1000 * (min(a[i][1], b[i][1]) - max(a[i][0], b[i][0])) for i in (1, 2)]
        result["samples"].append(dict(time_s=t, axis_gap_mm=1000 * (b[0][0] - a[0][1]),
                                      transverse_overlap_mm=overlaps, bounds_xyz_m=bounds))
    result["status"] = "measured world bounding boxes"
    return result


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[sys.argv.index("--") + 1:])
    destination.write_text(json.dumps(run(source), indent=2) + "\n")
