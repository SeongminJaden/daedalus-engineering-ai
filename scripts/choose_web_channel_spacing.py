"""Choose a bounded channel placement using sampled clearance and camera readiness."""
import json

from scripts import audit_web_capture_return as capture
from scripts import audit_web_workcell_static_clearance as clearance
from scripts import screen_web_workcell_channel_spacing as spacing
from scripts.screen_web_channel_capture_window import TIMES

OFFSETS = ((0., 0.), (.002, .001), (.004, .002), (.006, .003))
MIN_GAP_MM = 1.5


def audit():
    source, _ = spacing.build()
    options = []
    for rail, pin in OFFSETS:
        blob = source if rail == 0 else spacing.variant(source, rail, pin)
        gap = clearance.audit(blob, times=(.25, .75))
        camera = capture.compare(blob, TIMES)
        if gap["status"] != "measured" or camera["status"] != "measured":
            options.append(dict(rail_z_m=rail, pin_z_m=pin, sha256=spacing.digest(blob),
                                status="unresolved"))
            continue
        minimum = min(r["gap_mm"] for r in gap["rows"])
        passes = minimum >= MIN_GAP_MM and not camera["lost_times_s"]
        options.append(dict(rail_z_m=rail, pin_z_m=pin, sha256=spacing.digest(blob),
                            minimum_sampled_gap_mm=minimum,
                            lost_ready_times_s=camera["lost_times_s"],
                            added_ready_times_s=camera["added_times_s"],
                            status="passed" if passes else "failed"))
    eligible = [o for o in options if o["status"] == "passed"]
    chosen = min(eligible, key=lambda o: (o["rail_z_m"], o["pin_z_m"]), default=None)
    return dict(schema="daedalus.web_channel_spacing_choice.v1",
                source_sha256=spacing.digest(source), min_gap_mm=MIN_GAP_MM,
                clearance_times_s=[.25, .75], camera_times_s=list(TIMES), options=options,
                selected_sha256=chosen["sha256"] if chosen else None,
                scope="Retrospective local placement screen over sampled surfaces and source-projected "
                      "camera rays. No continuous clearance, rendered detection or WEB result.")

if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
