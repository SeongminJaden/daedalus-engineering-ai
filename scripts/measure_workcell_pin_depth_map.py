"""Compare overhead depth returns on the two roller-12 pin sites in WEB job 400."""
import argparse
import hashlib
import json
from pathlib import Path
from itertools import product

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map


def local_parts(scene, xz, half_extent=(.012, .008)):
    # Retain every triangle that can meet the viewport; no clipping in depth.
    parts = []
    for mesh in scene.dump():
        tri = mesh.triangles[:, :, [0, 2]]
        keep = np.all(tri.min(axis=1) <= xz + half_extent, axis=1) & np.all(
            tri.max(axis=1) >= xz - half_extent, axis=1)
        if keep.any():
            parts.append((mesh.metadata["name"], mesh.submesh([keep], append=True, repair=False)))
    return parts


def compare(directory, figure=None, all_sites=False, raster_file=None):
    if raster_file is not None and not all_sites:
        raise ValueError("The raster dataset requires all 48 sites")
    if figure is not None and all_sites:
        raise ValueError("The three-panel figure covers roller 12 only")
    ref = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400.json").read_text())
    scenes = {}
    hashes = {}
    for key, name in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / name
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        if hashes[key] != ref["geometry"][key]["sha256"]:
            raise ValueError("Unexpected workcell GLB")
        scenes[key] = trimesh.load_scene(path, process=False)
    rows, panels = [], []
    rasters = dict(source_y_m=[], removed_y_m=[], export_y_m=[], source_pin_mask=[])
    rollers = range(24) if all_sites else (12,)
    for roller, i in product(rollers, range(2)):
        z = (.0025, -.4025)[i]
        pin = f"pin-{roller:02}-{i}"
        target = [round(roller * .05, 6), .78, z]
        xz = np.array([target[0], z])
        parts = local_parts(scenes["source"], xz)
        full, owners = depth_map(parts, target, 1, 1)
        removed, background = depth_map([(n, m) for n, m in parts if n != pin], target, 1, 1)
        observed, _ = depth_map(local_parts(scenes["export"], xz), target, 1, 1)
        if figure is not None:
            panels.append((pin, (full, removed, observed)))
        mask = owners == pin
        if not mask.any() or not np.isfinite(removed[mask]).all() or not np.isfinite(observed[mask]).all():
            raise ValueError("Expected finite background and exported depths on visible pin rays")
        if raster_file is not None:
            for key, array in (("source_y_m", full), ("removed_y_m", removed), ("export_y_m", observed)):
                rasters[key].append(np.where(np.isfinite(array), array, np.nan))
            rasters["source_pin_mask"].append(mask)
        residual = (full[mask] - observed[mask]) * 1000
        against_removal = np.abs(observed[mask] - removed[mask]) * 1000
        rows.append(dict(pin=pin, target_m=target, source_pin_rays=int(mask.sum()),
                         export_finite_hits=int(np.isfinite(observed[mask]).sum()),
                         source_removal_background=sorted(set(background[mask])),
                         source_minus_export_depth_mm=np.percentile(residual, [0,50,100]).tolist(),
                         rays_with_export_depth_within_1mm_of_removed=int((against_removal <= 1).sum()),
                         rays_with_export_depth_within_1mm_of_source=int((abs(residual) <= 1).sum())))
    if figure is not None:
        from PIL import Image, ImageDraw

        canvas = Image.new("RGB", (652, 350), "white")
        draw = ImageDraw.Draw(canvas)
        for j, label in enumerate(("Source", "Source with pin removed", "WEB export")):
            draw.text((52 + j * 200, 6), label, fill="black")
        for i, (name, maps) in enumerate(panels):
            y = 30 + i * 145
            draw.text((4, y + 50), name[-4:], fill="black")
            for j, heights in enumerate(maps):
                # Fixed height scale for both views and every experiment.
                value = np.clip((heights - .735) / .070, 0, 1)
                raster = Image.fromarray(np.uint8(np.rint(255 * value)))
                canvas.paste(raster.resize((192,128), Image.Resampling.NEAREST), (52+j*200,y))
        draw.text((12, 320), "Overhead: 0.5 mm/pixel. Surface height: black 735 mm, white 805 mm (clipped).", fill="black")
        canvas.save(figure)
    result = dict(job=400, hashes=hashes, view="orthographic +Y", resolution_px=[48,32],
                pitch_mm=.5, depth_statistics=["minimum","median","maximum"], sites=rows)
    if all_sites:
        reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                                / "workcell-web-400-pins.json").read_text())
        if hashes["export"] != reference["export"]["sha256"]:
            raise ValueError("Section evidence is from a different export")
        summary = {"both": 0, "depth_only": 0, "section_only": 0, "neither": 0}
        for row in rows:
            _, index, side = row["pin"].split("-")
            bank = [s for s in reference["export"]["sections"] if (s["z_m"] < 0) == bool(int(side))]
            if len(bank) != 3:
                raise ValueError("Expected three section stations per bank")
            section = all(int(index) in s["roller_indices"] for s in bank)
            depth = 2 * row["rays_with_export_depth_within_1mm_of_source"] > row["source_pin_rays"]
            outcomes = {(True, True): "both", (True, False): "depth_only",
                        (False, True): "section_only", (False, False): "neither"}
            summary[outcomes[depth, section]] += 1
            row.update(section_trace_at_three_stations=section, majority_within_1mm_of_source=depth)
        result["site_comparison"] = summary
    if raster_file is not None:
        with Path(raster_file).open("wb") as stream:
            np.savez_compressed(stream, **rasters, site=[r["pin"] for r in rows],
                                target_world_m=[r["target_m"] for r in rows], pitch_m=.0005,
                                source_sha256=hashes["source"], export_sha256=hashes["export"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--figure", type=Path)
    parser.add_argument("--all-sites", action="store_true", help="Inspect all 48 workcell pin locations")
    parser.add_argument("--raster-file", type=Path, help="Save the full per-pixel dataset as NPZ (requires --all-sites)")
    args = parser.parse_args()
    print(json.dumps(compare(args.directory, args.figure, args.all_sites, args.raster_file), indent=2, allow_nan=False))
