"""Select near-threshold views and optionally export their six local GLBs."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.workcell_seam_area import (ANGLES, LAYOUTS, MIN_CHANGE, PITCH, ROOT, SHIFTS,
                                        controls_for_edges, coordinates, coverage, opening, strip_area)
from scripts.workcell_seam_roll import SIZE

AREA_SHA = "0438d21126abc430635f1dbee390ad985d7ede6c4cbd621880c499d4dc6c2f87"


def study(export=None):
    raw = (ROOT / "workcell-seam-area-v1.json").read_bytes()
    if sha256(raw).hexdigest() != AREA_SHA:
        raise ValueError("Unexpected area reference")
    prior = json.loads(raw)
    if prior["minimum_change"] != MIN_CHANGE:
        raise ValueError("Threshold changed")
    views = list(product(ANGLES, LAYOUTS, SHIFTS))
    files, records = {}, []
    for base, face, ref, normal, center in controls_for_edges():
        patches = {}
        for width in (0, 1.5, 2):
            _, blob, saved, offsets = opening(ref, normal, width)
            key = f"face-{face}-gap-{int(1000*width)}nm.glb"
            files[key] = blob
            digest = sha256(blob).hexdigest()
            if width:
                old, = (r for r in prior["results"] if r["face"] == face and r["width_um"] == width)
                if digest != old["candidate_sha256"]:
                    raise ValueError("Patch changed")
            actual = float(offsets.mean())
            peaks = strip_area(normal, actual).max(axis=1)
            patches[width] = (key, saved, actual, peaks)
        # One nearest miss and one nearest hit per edge. Break ties by original view order.
        selected = [int(np.argmin(abs(patches[w][3]-MIN_CHANGE))) for w in (1.5, 2)]
        coords = coordinates(normal, 16)[selected]
        background = coverage(ref, center, coords)
        for j, index in enumerate(selected):
            angle, layout, shift = views[index]
            cases = []
            for width, (key, mesh, actual, peaks) in patches.items():
                peak = float(peaks[index])
                measured = float(abs(coverage(mesh, center, coords[j:j+1])[0]-background[j]).max())
                if (peak >= MIN_CHANGE) != (width == 2) or (measured >= MIN_CHANGE) != (peak >= MIN_CHANGE):
                    raise ValueError("Inconsistent diagnostic label")
                cases.append(dict(file=key, decoded_um=actual, analytical_fraction=peak,
                                  sampled_fraction=measured, detected=peak >= MIN_CHANGE))
            records.append(dict(view_id=f"edge-{face}-view-{index}", face=face, view_index=index,
                                selected_for=("miss", "hit")[j], roll_deg=angle, layout=layout,
                                offsets_pixels=[list(x) for x in LAYOUTS[layout]], shift_um=shift,
                                camera_center_xz_m=(center[[0, 2]] + shift*1e-6*normal).tolist(),
                                plane_y_m=float(center[1]), cases=cases))
    if export is not None:
        export.mkdir(exist_ok=False)
        for name, blob in files.items():
            with (export / name).open("xb") as stream:
                stream.write(blob)
    return dict(schema="daedalus.seam_diagnostics.v1", source_sha256=base["source_sha256"],
                area_sha256=AREA_SHA, minimum_change=MIN_CHANGE, subrays_per_side=16,
                pixel_pitch_m=PITCH, frame_size=list(SIZE), viewing_direction="+Y", near_depth_um=1,
                files={name: sha256(blob).hexdigest() for name, blob in files.items()}, views=records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", type=Path, help="Create a new directory for the six GLBs")
    print(json.dumps(study(parser.parse_args().export), indent=2, sort_keys=True, allow_nan=False))
