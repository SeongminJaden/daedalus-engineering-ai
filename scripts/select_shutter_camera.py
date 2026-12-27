"""Rank two registered camera views by fixed-ray shutter interference."""
import json
import math

from scripts.bound_shutter_occlusion import audit as intervals

MIN_HIT_RAYS = 20


def select(reports):
    if set(reports) != {"original", "elevated"}:
        raise ValueError("Both registered views are required")
    source = {r["source_sha256"] for r in reports.values()}
    windows = {tuple(r["interval_s"]) for r in reports.values()}
    targets = {r["target"] for r in reports.values()}
    if len(source) != 1 or len(windows) != 1 or len(targets) != 1:
        raise ValueError("Unmatched source, interval or target")
    rows = {}
    for view, r in reports.items():
        if r["view"] != view:
            raise ValueError("Mismatched view")
        start, end = r["interval_s"]
        duration = end-start
        hits = [x for x in r["rays"] if x["target_hit"]]
        if duration <= 0 or len(hits) != r["target_rays"]:
            raise ValueError("Invalid interval or target count")
        blocked = []
        for ray in hits:
            span = ray["blocked_s"]
            if span is None:
                blocked.append(0.)
            else:
                a, b = span
                if not all(math.isfinite(x) for x in span) or not start <= a <= b <= end:
                    raise ValueError("Invalid ray interval")
                blocked.append(b-a)
        fraction = math.fsum(blocked)/(duration*len(hits)) if hits else None
        rows[view] = dict(target_rays=len(hits), total_rays=len(r["rays"]),
                          mean_shutter_fraction=fraction,
                          eligible=len(hits) >= MIN_HIT_RAYS)
    options = sorted((v for v in rows if rows[v]["eligible"]),
                     key=lambda v: (rows[v]["mean_shutter_fraction"], -rows[v]["target_rays"], v))
    return dict(schema="daedalus.shutter_camera_selection.v1", source_sha256=next(iter(source)),
                interval_s=list(next(iter(windows))), target=next(iter(targets)),
                minimum_hit_rays=MIN_HIT_RAYS, views=rows,
                preferred_for_local_review=options[0] if options else None,
                scope="Ranks shutter-only ray-time intersection under an illustrative hit-count gate. "
                      "Different views sample different rays. Other blockers and detection remain unassessed.")


def audit():
    return select({v: intervals(v) for v in ("original", "elevated")})


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
