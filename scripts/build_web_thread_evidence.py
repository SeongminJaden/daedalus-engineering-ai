"""Combine independent local motion and radial-gap screens for a threaded return."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_thread_clip_return import compare as clip
from scripts.audit_web_thread_return_clearance import compare as clearance
from scripts.prepare_web_thread_animation import animated
from scripts.prepare_web_threaded_fixture import digest


def packet(candidate, source=None):
    if source is None:
        source, _ = animated()
    motion = clip(candidate, source)
    gaps = clearance(candidate, source)
    expected = digest(source), digest(candidate)
    if any((r["source_sha256"], r["supplied_sha256"]) != expected for r in (motion, gaps)):
        raise ValueError("Thread evidence asset mismatch")
    return dict(schema="daedalus.web_thread_evidence.v1", source_sha256=expected[0],
                supplied_sha256=expected[1], motion=motion, clearance=gaps,
                service_provenance=None, credit_debit=None,
                scope="Independent local screens. Matching drive channels do not establish matching mesh gaps. "
                      "Service processing and continuous collision remain unverified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes()), indent=2, allow_nan=False))
