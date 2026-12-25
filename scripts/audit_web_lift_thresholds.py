"""Screen temporal lift errors across predeclared thresholds."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_coordinated_lift import audit
from scripts.audit_web_timewarp_control import warp_second
from scripts.prepare_complex_workcell_motion import build

THRESHOLDS_MM = (5., 15., 25.)


def compare(candidate):
    rows = [audit(candidate, threshold) for threshold in THRESHOLDS_MM]
    return dict(schema="daedalus.web_lift_thresholds.v1", rows=rows,
                scope="Fixed synthetic lift thresholds. Each row is a separate screening definition; "
                "no physical contact, safety or WEB performance is inferred.")


def controls():
    source, _ = build()
    return dict(identity=compare(source), delayed=compare(warp_second(source, .5)),
                advanced=compare(warp_second(source, 2.)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
