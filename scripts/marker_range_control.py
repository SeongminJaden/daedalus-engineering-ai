"""Replay the fronto-parallel range estimate from the job 402 corner record."""
import json
from math import dist
from pathlib import Path


def estimate_mm(view):
    if view["ids"] != [17]:
        return None
    corners = view["corners_px"]
    if len(corners) != 4:
        raise ValueError("Expected four ordered marker corners")
    mean_side_px = sum(dist(a, b) for a, b in zip(corners, corners[1:] + corners[:1])) / 4
    return 400 * 80 / mean_side_px  # focal length (px) times black border width (mm)


if __name__ == "__main__":
    record = Path(__file__).resolve().parents[1] / "docs/physical_ai/marker-web-402.json"
    job = json.loads(record.read_text())
    variants = ("mixed", "plain", "returned", "restored")
    print("width_px,reference_mm," + ",".join(f"{variant}_mm" for variant in variants))
    for width in job["mixed"]["views"]:
        estimates = (estimate_mm(job[variant]["views"][width]) for variant in variants)
        print(",".join([width, f"{32000 / int(width):.2f}"] +
                       ["NA" if value is None else f"{value:.2f}" for value in estimates]))
