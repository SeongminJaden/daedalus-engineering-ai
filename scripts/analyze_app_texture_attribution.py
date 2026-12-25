"""Attribute sampled APP RGB differences to image and UV mapping terms."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np

from scripts.validate_app_spatial_rows import texture_rows_consistent


def classify(image_delta, mapping_delta, tolerance):
    image, mapping = np.asarray(image_delta, dtype=float), np.asarray(mapping_delta, dtype=float)
    total = float(np.max(np.abs(image+mapping)))
    image_error, mapping_error = float(np.max(np.abs(image))), float(np.max(np.abs(mapping)))
    cancellation = float(np.max(np.abs(image)+np.abs(mapping)-np.abs(image+mapping)))
    if total <= tolerance:
        category = "masked" if max(image_error, mapping_error) > tolerance else "clear"
    elif image_error > tolerance and mapping_error > tolerance:
        category = "mixed"
    elif image_error > tolerance:
        category = "image"
    elif mapping_error > tolerance:
        category = "mapping"
    else:
        category = "combined_subthreshold"
    return dict(category=category, total_error=total, image_error=image_error,
                mapping_error=mapping_error, cancellation_levels=cancellation)


def groups(rows):
    remaining = {i for i, row in enumerate(rows) if row["category"] != "clear"}
    result = []
    while remaining:
        start = min(remaining)
        category = rows[start]["category"]
        stack, component = [start], []
        while stack:
            i = stack.pop()
            if i not in remaining or rows[i]["category"] != category:
                continue
            remaining.remove(i)
            component.append(i)
            x, y = divmod(i, 17)
            for a, b in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if 0 <= a < 17 and 0 <= b < 17:
                    stack.append(a*17+b)
        result.append(dict(category=category, probes=len(component),
                           x_range_m=[min(rows[i]["x"] for i in component), max(rows[i]["x"] for i in component)],
                           y_range_m=[min(rows[i]["y"] for i in component), max(rows[i]["y"] for i in component)],
                           peak_total_error=max(rows[i]["total_error"] for i in component),
                           peak_cancellation_levels=max(rows[i]["cancellation_levels"] for i in component)))
    return sorted(result, key=lambda r: (-r["probes"], r["category"], r["x_range_m"], r["y_range_m"]))


def analyze(screen):
    if (not isinstance(screen, dict) or screen.get("schema") != "daedalus.app_spatial_texture.v1"):
        raise ValueError("Expected spatial texture measurement")
    result = dict(schema="daedalus.app_texture_attribution.v1",
                  source_sha256=screen.get("source_sha256"), supplied_sha256=screen.get("supplied_sha256"),
                  scope="Sequential encoded-RGB image and mapping terms at registered XY probes. "
                        "Categories depend on the supplied image and tolerance. They do not establish "
                        "unique physical causes or rendered perception.")
    if screen.get("status") != "measured" or not texture_rows_consistent(screen):
        return dict(result, status="unresolved", reason="Incomplete or inconsistent spatial rows")
    tolerance = screen["tolerance_rgb_levels"]
    rows = []
    for row in screen["rows"]:
        rows.append(dict(x=row["x"], y=row["y"], **classify(
            row["image_delta_rgb"], row["mapping_delta_rgb"], tolerance)))
    counts = Counter(r["category"] for r in rows)
    return dict(result, status="measured", tolerance_rgb_levels=tolerance, counts=dict(sorted(counts.items())),
                max_cancellation_levels=max(r["cancellation_levels"] for r in rows),
                groups=groups(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("spatial_measurement", type=Path)
    args = p.parse_args()
    print(json.dumps(analyze(json.loads(args.spatial_measurement.read_text())), indent=2, allow_nan=False))
