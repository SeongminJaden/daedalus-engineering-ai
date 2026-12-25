"""Bind local motion, clearance, camera and topology screens for the indexer."""
import argparse
import json
from pathlib import Path

from scripts import web_indexer_camera as camera
from scripts import web_indexer_fixture as motion
from scripts import web_indexer_guard_clearance as clearance
from scripts import web_indexer_topology as topology


def packet(candidate, source=None):
    source = motion.fixture(guarded=True) if source is None else source
    expected = motion.digest(source), motion.digest(candidate)
    screens = {name: module.compare(candidate, source) for name, module in (
        ("motion", motion), ("clearance", clearance), ("camera", camera), ("topology", topology))}
    for result in screens.values():
        if (result["source_sha256"], result["supplied_sha256"]) != expected:
            raise ValueError("Screen asset mismatch")
    return dict(schema="daedalus.web_indexer_evidence.v1", source_sha256=expected[0],
                supplied_sha256=expected[1], screens=screens, service_provenance=None,
                credit_debit=None, scope="Local screens only. Camera measurements cover the named "
                "indexer parts, clearance uses a nominal cylinder, and topology uses invariants. "
                "No service result or continuous collision certification is established.")


def controls():
    source = motion.fixture(guarded=True)
    return dict(schema="daedalus.web_indexer_evidence_controls.v1",
                identity=packet(source, source),
                shifted_guard=packet(clearance.moved_guard(source), source),
                open_guard=packet(topology.open_guard(source), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
