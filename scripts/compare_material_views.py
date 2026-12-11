"""Compare three fixed-camera sphere renders on their common opaque pixels."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def compare(source, exported, restored):
    views = (source, exported, restored)
    if any(view.shape != (128, 512, 4) or view.dtype != np.uint8 for view in views):
        raise ValueError("Expected three 512 × 128 RGBA8 images")
    rows = []
    for i, tile in enumerate(np.split(np.stack(views), 4, axis=2)):
        mask = (tile[..., 3] == 255).all(axis=0)
        if not mask.any():
            raise ValueError(f"No common opaque pixels for sphere {i}")
        rgb = tile[:, mask, :3].astype(np.int16)
        errors = np.abs(rgb[1:] - rgb[0]).mean(axis=(1, 2))
        rows.append(dict(sphere=i, common_pixels=int(mask.sum()),
                         export_rgb_mae=float(errors[0]), restored_rgb_mae=float(errors[1])))
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "exported", "restored"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    images = []
    for path in (args.source, args.exported, args.restored):
        with Image.open(path) as image:
            images.append(np.array(image))
    print(json.dumps(compare(*images), indent=2))
