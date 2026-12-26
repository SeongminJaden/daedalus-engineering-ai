"""Evaluate the coordinated channel control over a fixed camera sampling grid."""
import json
from pathlib import Path

from scripts import audit_web_capture_return as capture
from scripts import screen_web_workcell_channel_spacing as spacing

TIMES = tuple(.25 + i / 32 for i in range(9))


def windows(times, ready):
    """Group adjacent sampled times. Intervening times remain unmeasured."""
    ready = set(ready)
    if not ready.issubset(times) or list(times) != sorted(set(times)):
        raise ValueError("Expected ordered unique sample times and a subset of ready times")
    groups = []
    for time in times:
        if time in ready:
            if not groups or groups[-1][-1] != previous:
                groups.append([])
            groups[-1].append(time)
        previous = time
    return groups


def audit():
    source, _ = spacing.build()
    supplied = spacing.variant(source)
    prior = json.loads((Path(__file__).resolve().parents[1] /
                        "docs/physical_ai/web-channel-spacing-control-v1.json").read_text())
    if prior["source_sha256"] != spacing.digest(source) or prior["supplied_sha256"] != spacing.digest(supplied):
        raise ValueError("Channel control identity changed")
    result = capture.compare(supplied, TIMES)
    if result["status"] != "measured":
        raise ValueError("Unresolved capture grid")
    return dict(schema="daedalus.web_channel_capture_window.v1",
                source_sha256=result["source_sha256"], supplied_sha256=result["supplied_sha256"],
                view=result["view"], times_s=list(TIMES), criteria=result["criteria"],
                source_sample_groups_s=windows(TIMES, result["source_ready_times_s"]),
                supplied_sample_groups_s=windows(TIMES, result["supplied_ready_times_s"]),
                lost_times_s=result["lost_times_s"], added_times_s=result["added_times_s"],
                rows=result["rows"],
                scope="Adjacent passing samples do not certify continuous visibility. "
                      "Source-projected rays and translation only. No WEB output or rendered detection.")

if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
