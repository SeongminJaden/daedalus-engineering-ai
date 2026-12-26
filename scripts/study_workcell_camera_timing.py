"""Compare a delayed pin track at an active frame and a shared plateau."""
import json

from scripts.audit_web_timewarp_control import warp_second
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.review_workcell_camera_receipt import measure, sha

TIMES = (.5, .75)


def audit():
    source, _ = build()
    delayed = warp_second(source, .5)
    frames = [measure(delayed, time) for time in TIMES]
    if any(f["source_sha256"] != sha(source) or f["output_sha256"] != sha(delayed)
           or f["status"] != "measured" for f in frames):
        raise ValueError("Unresolved or mismatched camera controls")
    return dict(schema="daedalus.workcell_camera_timing.v1", synthetic=True,
                source_sha256=sha(source), delayed_sha256=sha(delayed),
                delayed_target=list(TRACKS)[1], frames=frames,
                scope="A single synthetic pin time warp. Fixed source crops at two instants "
                      "can reveal a timing error hidden by a shared plateau. No continuous "
                      "visibility, rendered detection or service output is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
