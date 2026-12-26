"""Choose the lowest measured frame rate meeting sampled exposure-error caps."""
import argparse
import json
from pathlib import Path

from scripts.screen_workcell_exposure_error import screen


def select(comparison, centroid_cap_px, spread_error_cap_px):
    screened = screen(comparison, centroid_cap_px, spread_error_cap_px)
    rates = {}
    for row in screened["rows"]:
        rates.setdefault(row["fps"], []).append(row)
    options = []
    for fps, rows in sorted(rates.items()):
        known = [r for r in rows if r["status"] != "unresolved"]
        failures = sum(r["status"] == "exceeds_caps" for r in known)
        status = ("failed" if failures else "unresolved" if len(known) != len(rows)
                  else "within_sampled_caps")
        options.append(dict(fps=fps, status=status, failed_samples=failures,
                            unresolved_samples=len(rows)-len(known),
                            max_centroid_error_px=max((r["centroid_error_px"] for r in known), default=None),
                            max_spread_error_px=max((r["spread_error_px"] for r in known), default=None)))
    eligible = [r["fps"] for r in options if r["status"] == "within_sampled_caps"]
    return dict(schema="daedalus.workcell_exposure_rate_choice.v1",
                source_sha256=screened["source_sha256"], candidate_sha256=screened["candidate_sha256"],
                centroid_cap_px=centroid_cap_px, spread_error_cap_px=spread_error_cap_px,
                options=options, selected_fps=min(eligible, default=None),
                scope="Lowest qualifying registered rate under sampled source-center projection "
                      "errors. No detector, hardware or service performance is established.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("comparison", type=Path)
    p.add_argument("--centroid-cap-px", required=True, type=float)
    p.add_argument("--spread-error-cap-px", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(select(json.loads(args.comparison.read_bytes()), args.centroid_cap_px,
                            args.spread_error_cap_px), indent=2, allow_nan=False))
