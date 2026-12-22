"""Sweep sampled contact footprints on the same WEB 400 roller centers."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_contact as prior

PARENT = "c52cb5246f6e497f4360543aaaa9822e9d7ab758d9250084ac033dcd602d3fb6"
CENTERS = list(range(-4, 5))
WIDTHS = [0, 1, 2, 4, 8]


def sweep(source, target, x):
    if source.shape != target.shape or source.shape != x.shape or not np.isfinite([source, target]).all():
        raise ValueError("Incomplete footprint")
    def shift(center, width):
        mask = abs(x-center) <= width/2
        return prior.contact(source[mask], target[mask])["first_touch_shift_mm"]
    return [[shift(c, w) for c in CENTERS] for w in WIDTHS]


def patches(directory, pitch, extent=8):
    raw = (prior.ROOT / "workcell-roller-contact-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed contact control")
    parent = json.loads(raw)
    points = [p for p in prior.sites() if p[0].startswith("roller-")]
    offsets = np.array([(x,z) for x in np.arange(-extent,extent+pitch/2,pitch) for z in (-1,0,1)])
    lookup = [tuple(p) for p in offsets]
    control = [lookup.index(tuple(p)) for p in parent["offsets_xz_mm"]]
    hashes = json.loads((prior.ROOT / "workcell-web-400.json").read_bytes())["geometry"]

    def scan(file, key):
        data = (directory / file).read_bytes()
        if sha256(data).hexdigest() != hashes[key]["sha256"]:
            raise ValueError("Changed scene")
        return prior.sample(prior.load(data), points=points, offsets=offsets/1000)

    source, original = scan("workcell.glb", "source")
    target, observed = scan("workcell_glb.low.glb", "export")
    for old in parent["cases"]:
        i = old["roller"]
        name = f"roller-{i:02d}"
        if points[i][0] != name or not np.all(original[i] == name) or not np.all(observed[i] == name):
            raise ValueError("Changed dense ownership")
        a, b = source[i]*1000, target[i]*1000
        np.testing.assert_allclose(b[control]-a[control], old["point_shifts_mm"], atol=1e-8, rtol=0)
        yield i, offsets, a, b


def scan_grid(directory, pitch):
    rows = [dict(roller=i, shifts_mm=sweep(a, b, offsets[:,0]))
            for i, offsets, a, b in patches(directory, pitch)]
    return dict(schema="daedalus.roller_footprint.v1", parent_sha256=PARENT,
                centers_mm=CENTERS, widths_mm=WIDTHS, pitch_mm=pitch, cases=rows,
                scope="WEB 400 sampled first contact. Rows by X width, columns by X center. "
                "Three Z samples at -1, 0, 1 mm. Positive means earlier contact. "
                "Width zero is a transverse line. No continuous contact or force prediction.")


def study(directory):
    result = scan_grid(directory, .25)
    fine = scan_grid(directory, .125)
    for old, new in zip(result["cases"], fine["cases"], strict=True):
        if old["roller"] != new["roller"]:
            raise ValueError("Changed grid population")
        old["fine_shifts_mm"] = new["shifts_mm"]
    result["fine_pitch_mm"] = fine["pitch_mm"]
    return result


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
