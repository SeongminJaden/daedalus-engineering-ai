"""Trace held-out component rays through the entire source and job 400 assembly."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.check_workcell_fixed_rays import compare as trace


TARGET = "bushing-3-0"


def compare(data, decoded=None):
    raw = (data / "workcell-web-400-barrel-holdout.json").read_bytes()
    plan = json.loads(raw)
    if plan["elevation_deg"] != 30 or plan["side_order"] != ["left", "right"]:
        raise ValueError("Unexpected camera convention")
    report = trace(data, decoded, angles=plan["azimuth_deg"], insets=(plan["inset_um"],))
    result = {"plan_sha256": hashlib.sha256(raw).hexdigest()}
    for key, scene in report.items():
        mask = plan["masks"]["source" if key == "workcell.glb" else "workcell"]
        hits = []
        for row, bit in zip(scene["rows"], mask, strict=True):
            hit = row["hit"]
            owner = hit["node"] if hit else None
            if owner == TARGET and bit == "0":
                raise ValueError("Assembly hit a missing component")
            hits.append([owner, round(hit["depth_um"], 3) if hit else None])
        result[key] = dict(sha256=scene["sha256"], first_hits=hits)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decoded", type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"), parser.parse_args().decoded), allow_nan=False))
