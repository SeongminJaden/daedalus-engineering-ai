"""Orthographic pixel-footprint control for registered checker targets."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

from scripts.checker_junctions import PANEL, ROOT, junctions


def footprints(pixels, phase, texels, start, end):
    """Average the nearest-texel field across pixels containing cell centers."""
    centers = (np.arange(32)+.5)/32
    left = (np.floor(centers*pixels-phase)+phase)/pixels
    right = left + 1/pixels
    bounds = start + np.array([left, right])*(end-start)
    lo, hi = np.sort(bounds, axis=0)
    edges = np.linspace(0, 1, texels+1)
    overlap = np.minimum(hi[:,None], edges[1:])-np.maximum(lo[:,None], edges[:-1])
    weights = np.maximum(overlap, 0)/(hi-lo)[:,None]
    weights[(left < -1e-12) | (right > 1+1e-12)] = np.nan
    return weights


def camera(red, uv, pixels, phase):
    """UV corners in world XY order BL, BR, TL, TR. Allow axis swaps and flips."""
    origin, x, y, opposite = np.asarray(uv)
    dx, dy = x-origin, y-origin
    if not np.allclose(x+y-origin, opposite, atol=1e-7, rtol=0):
        raise ValueError("Non-affine UV")
    if abs(dx[0]) < 1e-8:
        red, origin, dx, dy = red.T, origin[::-1], dx[::-1], dy[::-1]
    if abs(dx[1])+abs(dy[0]) > 1e-7 or min(abs(dx[0]),abs(dy[1])) < 1e-8:
        raise ValueError("Expected axis-aligned nondegenerate UV mapping")
    wx = footprints(pixels, phase, red.shape[1], origin[0], origin[0]+dx[0])
    wy = footprints(pixels, phase, red.shape[0], origin[1], origin[1]+dy[1])
    return wy @ red @ wx.T


def measure(blob, digest, node):
    if sha256(blob).hexdigest() != digest:
        raise ValueError("Unexpected GLB")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    pose,key = scene.graph[node]
    mesh = scene.geometry[key].copy().apply_transform(pose)
    xy = mesh.vertices[:,:2]
    if len(xy) != 4 or np.ptp(mesh.vertices[:,2]) > 1e-8 or len(mesh.faces) != 2:
        raise ValueError("Expected rectangular checker")
    codes = (xy > xy.mean(axis=0)) @ np.array([1,2])
    if sorted(codes) != [0,1,2,3] or any(len(np.unique(axis)) != 2 for axis in xy.T):
        raise ValueError("Unregistered rectangle")
    uv = mesh.visual.uv[np.argsort(codes)]
    red = np.asarray(mesh.visual.material.baseColorTexture.convert("RGB"))[::-1,:,0]
    rows = []
    for size in (16,32,48,64,96,128):
        for phase in (0., .25, .5):
            values = camera(red, uv, size, phase)
            rows.append(dict(target_pixels=size, offset_px=phase, **junctions(values),
                             red_span=round(float(np.nanmax(values)-np.nanmin(values)),6)))
    return dict(sha256=digest, uv_bl_br_tl_tr=uv.tolist(), trials=rows)


def study(path):
    prior = json.loads((ROOT/"inspection-stage-web-348.json").read_text())["measurements"]
    with zipfile.ZipFile(ROOT/"inspection-stage-001.zip") as stage, zipfile.ZipFile(ROOT/"app-workcell-001.zip") as kit:
        return dict(schema="daedalus.checker_camera.v1",
                    offline_panel=measure(kit.read("inspection-grid-4.glb"), PANEL, "inspection-grid-0000"),
                    stage_source=measure(stage.read("inspection-stage.glb"), prior["source"]["sha256"], "inspection-target"),
                    web_348=measure(path.read_bytes(), prior["returned"]["sha256"], "inspection-target"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
