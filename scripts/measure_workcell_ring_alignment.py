"""Compare vertical and full-ring-guided pin passage through every job 400 bushing."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.compare_bushing_context import guided_margin_um, ring_alignments
from scripts.measure_bushing_probe_tilt import bushings


def measure(directory):
    source_path = directory / "workcell.glb"
    export_path = directory / "decoded.glb"
    source, export = bushings(source_path), bushings(export_path)
    if len(source) != 36 or set(source) != set(export):
        raise ValueError("Expected 36 matching bushing names")
    rows = []
    for name, original in sorted(source.items()):
        pivot = original.bounds.mean(axis=0)
        pivot[1] = .787  # Common top-face CAD datum.
        row = dict(name=name, pivot_m=pivot.tolist())
        for key, part in (("source", original), ("export", export[name])):
            ring = ring_alignments(part, original, pivot)
            full, = (fit for fit in ring["fits"] if len(fit["sites"]) == 16)
            row[key] = dict(vertical_margin_um=guided_margin_um(part, pivot, [0., 0.], 9.6),
                            slope_xz=full["slope_xz"], tilt_deg=full["tilt_deg"],
                            guided_margin_um=full["margin_on_own_mesh_um"],
                            guided_margin_on_source_um=full["margin_on_source_um"])
        rows.append(row)
    return dict(job=400, diameter_mm=19.2, ring_radius_mm=15, ring_sites=16,
                sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (source_path, export_path)}, bushings=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(measure(parser.parse_args().directory), indent=2, allow_nan=False))
