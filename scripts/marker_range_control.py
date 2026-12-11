"""Replay the fronto-parallel range estimate from the job 402 corner record."""
import argparse
import json
from math import dist, isfinite
from pathlib import Path


def estimate_mm(view):
    if view["ids"] != [17]:
        return None
    corners = view["corners_px"]
    if len(corners) != 4 or any(len(point) != 2 or not all(map(isfinite, point)) for point in corners):
        raise ValueError("Expected four ordered marker corners")
    if len(set(map(tuple, corners))) != 4:
        raise ValueError("Expected four distinct marker corners")
    mean_side_px = sum(dist(a, b) for a, b in zip(corners, corners[1:] + corners[:1])) / 4
    return 400 * 80 / mean_side_px  # focal length (px) times black border width (mm)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-views", type=Path, help="JSON from prepare_fiducial_target.py --views")
    args = parser.parse_args()
    record = Path(__file__).resolve().parents[1] / "docs/physical_ai/marker-web-402.json"
    job = json.loads(record.read_text())
    variants = ("mixed", "plain", "returned", "restored")
    if args.candidate_views:
        views = json.loads(args.candidate_views.read_text())
        if views.keys() != job["mixed"]["views"].keys():
            parser.error("Candidate must include all six camera widths from the frozen renderer")
        job["candidate"] = {"views": views}
        variants += ("candidate",)
    print("width_px,reference_mm," + ",".join(f"{variant}_mm" for variant in variants))
    for width in job["mixed"]["views"]:
        estimates = (estimate_mm(job[variant]["views"][width]) for variant in variants)
        print(",".join([width, f"{32000 / int(width):.2f}"] +
                       ["NA" if value is None else f"{value:.2f}" for value in estimates]))
