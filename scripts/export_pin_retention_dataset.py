"""Export paired depth features and independently computed section labels for WEB job 400."""
import argparse
import json
from pathlib import Path


def records(depth, sections):
    if depth["job"] != 400 or sections["job"] != 400:
        raise ValueError("Expected job 400 evidence")
    for asset in ("source", "export"):
        if depth["hashes"][asset] != sections[asset]["sha256"]:
            raise ValueError(f"Different {asset} geometry in depth and section records")
    sites = {row["pin"]: row for row in depth["sites"]}
    expected = [f"pin-{i:02}-{side}" for i in range(24) for side in range(2)]
    if set(sites) != set(expected) or len(depth["sites"]) != len(expected):
        raise ValueError("Expected exactly one depth record for each of 48 sites")
    traces = {}
    for asset in ("source", "export"):
        for side in range(2):
            rows = [s for s in sections[asset]["sections"] if (s["z_m"] < 0) == bool(side)]
            stations = {z for z in sections["stations_z_m"] if (z < 0) == bool(side)}
            if len(stations) != 3 or len(rows) != 3 or {r["z_m"] for r in rows} != stations:
                raise ValueError(f"Missing or duplicate section in {asset} bank {side}")
            traces[asset, side] = set.intersection(*(set(s["roller_indices"]) for s in rows))

    result = []
    for name in expected:
        _, index, side = name.split("-")
        if int(index) not in traces["source", int(side)]:
            raise ValueError(f"Source does not support the expected target at {name}")
        site = sites[name]
        result.append(dict(scene_group="complex-workcell-001", job=400, site=name,
                           source_sha256=depth["hashes"]["source"], export_sha256=depth["hashes"]["export"],
                           target_world_m=site["target_m"], source_pin_rays=site["source_pin_rays"],
                           export_finite_hits=site["export_finite_hits"],
                           rays_within_1mm_of_source=site["rays_with_export_depth_within_1mm_of_source"],
                           rays_within_1mm_of_removal_control=site["rays_with_export_depth_within_1mm_of_removed"],
                           source_minus_export_depth_mm=site["source_minus_export_depth_mm"],
                           retained_at_three_sections=int(index) in traces["export", int(side)]))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    base = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    depth, sections = [json.loads((base / f"workcell-web-400-{suffix}.json").read_text())
                       for suffix in ("pin-bank-depth", "pins")]
    args.output.write_text("".join(json.dumps(r, allow_nan=False) + "\n" for r in records(depth, sections)))
