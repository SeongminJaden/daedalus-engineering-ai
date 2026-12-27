"""Screen visible source cues under hypothetical spool texture mip truncation."""
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.review_label_roll_texture_motion import sample
from scripts.screen_app_mip_residency import levels
from scripts.screen_label_roll_texture_visibility import BACKGROUND, probe_coordinates

VISIBILITY = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-label-roll-texture-visibility-v1.json"
VISIBILITY_SHA = "cd67cfcb9b8447101f480fe1d0f04584c6eeb7577a34414c8b7e2d88791f74b9"
CONTRAST_FRACTION = 0.5


def contrast(rgb):
    return np.linalg.norm(np.asarray(rgb, dtype=float) - BACKGROUND, axis=1)


def mip_samples(image, uv, level):
    h, w = image.shape[:2]
    chain = levels(w, h)
    if type(level) is not int or not 0 <= level < len(chain):
        raise ValueError("Invalid mip level")
    size = chain[level]
    reduced = Image.fromarray(image).resize((size["width"], size["height"]), Image.Resampling.BOX)
    return sample(uv, np.asarray(reduced)), sum(row["rgba8_bytes"] for row in chain[level:])


def audit():
    source = build()
    raw = VISIBILITY.read_bytes()
    if sha(source) != SOURCE_SHA or sha256(raw).hexdigest() != VISIBILITY_SHA:
        raise ValueError("Changed source or visibility evidence")
    visibility = json.loads(raw)
    points, uv, image = probe_coordinates(source)
    rgb = sample(uv, image)
    if visibility["source_sha256"] != SOURCE_SHA or len(visibility["probes"]) != len(points):
        raise ValueError("Unbound visibility evidence")
    for i, row in enumerate(visibility["probes"]):
        if (row["id"] != i or not np.allclose(row["point_m"], points[i], atol=1e-12, rtol=0)
                or row["rgb"] != rgb[i].tolist()):
            raise ValueError("Changed visibility probe")
    baseline = contrast(rgb)
    results = []
    for level in (0, 1, 2, 3, 4, 5, 6):
        sampled, resident = mip_samples(image, uv, level)
        current = contrast(sampled)
        views = {}
        for name, view in visibility["views"].items():
            rows = []
            for frame in view["rows"]:
                cues = frame["visible_cues"]
                if any(baseline[i] == 0 for i in cues):
                    raise ValueError("Non-cue in visibility evidence")
                attenuated = [i for i in cues if current[i] < CONTRAST_FRACTION * baseline[i]]
                rows.append(dict(time_s=frame["time_s"], source_visible_cues=len(cues),
                                 attenuated_probe_ids=attenuated))
            views[name] = rows
        results.append(dict(first_resident_level=level, spool_rgba8_mip_bytes=resident,
                            mean_rgb_error=float(np.abs(sampled-rgb).mean()), views=views))
    return dict(schema="daedalus.label_roll_texture_mips.v1", source_sha256=SOURCE_SHA,
                visibility_sha256=VISIBILITY_SHA, contrast_fraction=CONTRAST_FRACTION, rows=results,
                scope="Hypothetical spool-only RGBA8 mip residency and encoded-RGB box filtering. "
                      "Attenuation is relative to source contrast against the background, at registered "
                      "geometrically visible probes. No rendered detection, GPU residency or service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
