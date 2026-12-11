"""Replay the job 400 crown detector under a known XZ registration offset."""
import json

import numpy as np

from scripts.measure_roller_background_transfer import DATA, crown_height_mm


def evaluate():
    labels = [json.loads(line) for line in (DATA / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    with np.load(DATA / "workcell-web-400-pin-rasters.npz", allow_pickle=False) as data:
        if data["site"].tolist() != [row["site"] for row in labels]:
            raise ValueError("Site ordering differs between images and section labels")
        hashes = {k: str(data[k + "_sha256"]) for k in ("source", "export")}
        if any(row[k + "_sha256"] != digest for row in labels for k, digest in hashes.items()):
            raise ValueError("Asset hash differs between images and section labels")
        intact = crown_height_mm(data["source_y_m"]).min()
        removed = crown_height_mm(data["removed_y_m"]).max()
        if removed >= intact:
            raise ValueError("Calibration controls overlap")
        threshold = float((intact + removed) / 2)
        export = data["export_y_m"]
        truth = np.array([row["retained_at_three_sections"] for row in labels])
        offsets = list(range(-8, 9))
        false_positive, false_negative = [], []
        for dz in offsets:
            fp, fn = [], []
            for dx in offsets:
                present = crown_height_mm(export, x_px=dx, z_px=dz) > threshold
                fp.append(int(np.count_nonzero(present & ~truth)))
                fn.append(int(np.count_nonzero(~present & truth)))
            false_positive.append(fp)
            false_negative.append(fn)
        return dict(job=400, sha256=hashes, pitch_m=float(data["pitch_m"]), threshold_mm=threshold,
                    world_x_px_columns=offsets, world_z_px_rows=offsets,
                    false_positive=false_positive, false_negative=false_negative)


if __name__ == "__main__":
    print(json.dumps(evaluate(), allow_nan=False))
