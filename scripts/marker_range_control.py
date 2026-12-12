"""Replay the fronto-parallel range estimate from the job 402 corner record."""
import argparse
import json
import sys
from math import atan2, cos, degrees, dist, hypot, isfinite, radians, sin
from pathlib import Path


def estimate_mm(view):
    if view["ids"] != [17]:
        return None
    corners = view["corners_px"]
    if len(corners) != 4 or any(len(point) != 2 or not all(map(isfinite, point)) for point in corners):
        raise ValueError("Expected four ordered marker corners")
    if len(set(map(tuple, corners))) != 4:
        raise ValueError("Expected four distinct marker corners")
    # In the renderer's image coordinates (+Y down), detector corners run clockwise.
    for i, (ax, ay) in enumerate(corners):
        bx, by = corners[(i + 1) % 4]
        cx, cy = corners[(i + 2) % 4]
        if (bx - ax) * (cy - by) <= (by - ay) * (cx - bx):
            raise ValueError("Expected a strictly convex clockwise marker in image coordinates")
    mean_side_px = sum(dist(a, b) for a, b in zip(corners, corners[1:] + corners[:1])) / 4
    return 400 * 80 / mean_side_px  # focal length (px) times black border width (mm)


def planar_change(reference, candidate, width_px):
    """Compare registered marker centers and in-plane headings at the reference depth."""
    if estimate_mm(reference) is None or estimate_mm(candidate) is None:
        return None
    a, b = reference["corners_px"], candidate["corners_px"]
    ax, ay = (sum(v)/4 for v in zip(*a))
    bx, by = (sum(v)/4 for v in zip(*b))
    dot = cross = 0.
    for (x, y), (u, v) in zip(a, b):
        x, y, u, v = x-ax, y-ay, u-bx, v-by
        dot += x*u + y*v
        cross += x*v - y*u
    if not (dot or cross):
        raise ValueError("Corresponding corners do not define an in-plane rotation")
    return (bx-ax)*80/width_px, (by-ay)*80/width_px, degrees(atan2(cross, dot))


def transfer_change(change, right_mm, down_mm):
    """Propagate a relative planar rigid transform to a reference-plane offset."""
    dx, dy, angle = change
    theta = radians(angle)
    right = dx + (cos(theta)-1)*right_mm - sin(theta)*down_mm
    down = dy + sin(theta)*right_mm + (cos(theta)-1)*down_mm
    return right, down, hypot(right, down)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate-views", type=Path, help="JSON from prepare_fiducial_target.py --views")
    parser.add_argument("--planar-change", action="store_true",
                        help="Compare image-plane center shift and clockwise heading with the mixed source")
    parser.add_argument("--target-offset-mm", type=float, nargs=2, metavar=("RIGHT", "DOWN"),
                        help="Transfer the detected pose change to a point offset in the source image plane")
    args = parser.parse_args()
    if args.target_offset_mm and not all(map(isfinite, args.target_offset_mm)):
        parser.error("Target offsets must be finite")
    record = Path(__file__).resolve().parents[1] / "docs/physical_ai/marker-web-402.json"
    job = json.loads(record.read_text())
    variants = ("mixed", "plain", "returned", "restored")
    if args.candidate_views:
        views = json.loads(args.candidate_views.read_text())
        if views.keys() != job["mixed"]["views"].keys():
            parser.error("Candidate must include all six camera widths from the frozen renderer")
        job["candidate"] = {"views": views}
        variants += ("candidate",)
    if args.planar_change or args.target_offset_mm:
        last = "length_mm" if args.target_offset_mm else "clockwise_deg"
        print(f"width_px,variant,right_mm,down_mm,{last}")
        for width, reference in job["mixed"]["views"].items():
            for variant in variants[1:]:
                result = planar_change(reference, job[variant]["views"][width], int(width))
                if result is not None and args.target_offset_mm:
                    result = transfer_change(result, *args.target_offset_mm)
                values = "NA,NA,NA" if result is None else ",".join(f"{x:.5f}" for x in result)
                print(f"{width},{variant},{values}")
        sys.exit(0)
    print("width_px,reference_mm," + ",".join(f"{variant}_mm" for variant in variants))
    for width in job["mixed"]["views"]:
        estimates = (estimate_mm(job[variant]["views"][width]) for variant in variants)
        print(",".join([width, f"{32000 / int(width):.2f}"] +
                       ["NA" if value is None else f"{value:.2f}" for value in estimates]))
