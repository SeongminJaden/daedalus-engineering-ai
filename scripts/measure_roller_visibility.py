"""Orthographic first-hit comparison of the two WEB 405 pin sites."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def depth_map(parts, target, along, toward, pitch=.0005, resolution=(48, 32)):
    """Orthographic double-sided rays through pixel centres, cast from axis infinity.

    Depth increases toward the observer. A miss has depth minus infinity.
    """
    axes = [i for i in range(3) if i != along]
    width, height = resolution
    u, v = np.meshgrid((np.arange(width) + .5 - width / 2) * pitch + target[axes[0]],
                       (height / 2 - np.arange(height) - .5) * pitch + target[axes[1]])
    depth = np.full((height, width), -np.inf)
    owners = np.full((height, width), "", dtype=object)
    for name, mesh in parts:
        for tri in mesh.triangles:
            a, b, c = tri[:, axes]
            e, f = b - a, c - a
            det = e[0] * f[1] - e[1] * f[0]
            if abs(det) < 1e-18:
                continue
            x, y = u - a[0], v - a[1]
            w1, w2 = (x * f[1] - y * f[0]) / det, (e[0] * y - e[1] * x) / det
            inside = (w1 >= -1e-10) & (w2 >= -1e-10) & (w1 + w2 <= 1 + 1e-10)
            z = (tri[0, along] + w1 * (tri[1, along] - tri[0, along])
                 + w2 * (tri[2, along] - tri[0, along])) * toward
            mask = inside & (z > depth)
            depth[mask], owners[mask] = z[mask], name
    return depth, owners


def compare(directory, figure=None):
    meshes, hashes = {}, {}
    for key, filename in (("source", "roller-12.glb"), ("export", "roller-12_glb.low.glb")):
        path = directory / filename
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        meshes[key] = [(mesh.metadata["name"], mesh) for mesh in
                       trimesh.load_scene(path, process=False).dump()]
    rows, panels = [], []
    for i, z in enumerate((.0025, -.4025)):
        target = [.6, .78, z]
        pin = f"pin-12-{i}"
        without = [(n, m) for n, m in meshes["source"] if n != pin]
        if len(without) != len(meshes["source"]) - 1:
            raise ValueError(f"Expected a unique source mesh named {pin}")
        for view, along, toward in (("overhead", 1, 1), ("outside_rail", 2, 1 if i == 0 else -1)):
            full, owners = depth_map(meshes["source"], target, along, toward)
            removed, _ = depth_map(without, target, along, toward)
            observed, _ = depth_map(meshes["export"], target, along, toward)
            both = np.isfinite(full) & np.isfinite(removed)
            changed = np.isfinite(full) != np.isfinite(removed)
            changed[both] = np.abs(full[both] - removed[both]) > 1e-9
            pin_mask = owners == pin
            if np.any(changed != pin_mask):
                raise ValueError("Source removal and nearest-face attribution differ")
            if figure is not None and view == "overhead":
                panels.append((pin, full, pin_mask, removed, observed))
            remain = np.isfinite(observed[pin_mask])
            rows.append(dict(pin=pin, target_xyz_m=target, view=view,
                             camera_axis="XYZ"[along], camera_side=toward,
                             source_pin_first_hits=int(pin_mask.sum()),
                             changes_after_pin_removal=int(changed.sum()),
                             misses_after_pin_removal=int((pin_mask & ~np.isfinite(removed)).sum()),
                             export_hits_on_source_pin_rays=int(remain.sum()),
                             export_misses_on_source_pin_rays=int((~remain).sum()),
                             source_total_hits=int(np.isfinite(full).sum()),
                             export_total_hits=int(np.isfinite(observed).sum())))
    if figure is not None:
        from PIL import Image, ImageDraw

        image = Image.new("RGB", (660, 338), "white")
        draw = ImageDraw.Draw(image)
        for j, label in enumerate(("Source", "Source with one pin removed", "WEB export")):
            draw.text((18 + j * 216, 8), label, fill="black")
        for i, (pin, full, mask, removed, observed) in enumerate(panels):
            y = 29 + i * 150
            draw.text((18, y), f"{pin}    Overhead", fill="black")
            for j, depths in enumerate((full, removed, observed)):
                rgb = np.empty((*depths.shape, 3), dtype=np.uint8)
                rgb[:] = [238, 241, 245]
                rgb[np.isfinite(depths)] = [72, 90, 111]
                if j == 0:
                    rgb[mask] = [197, 94, 30]
                image.paste(Image.fromarray(rgb).resize((192, 128), Image.Resampling.NEAREST),
                            (18 + j * 216, y + 16))
        draw.text((18, 325), "Orange = source pin   Slate = first surface   Light grey = no surface",
                  fill="black")
        image.save(figure)
    return dict(job=405, sha256=hashes, units="metres", pitch_m=.0005,
                resolution_px=[48, 32], view_model="orthographic opaque first surface", views=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--figure", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, args.figure), indent=2, allow_nan=False))
