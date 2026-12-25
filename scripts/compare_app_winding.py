"""Compare a supplied closed GLB with a synthetic box winding reference."""
import argparse
import json
from pathlib import Path

import trimesh

from scripts.audit_app_winding import inspect, load
from scripts.prepare_web_threaded_fixture import digest


def reference():
    return trimesh.creation.box(extents=[.04, .06, .08]).export(file_type="glb")


def compare(candidate):
    source = reference()
    a, b = inspect(load(source)), inspect(load(candidate))
    volume = b["signed_volume_m3"]
    status = ("unresolved_open_or_nonmanifold" if not b["closed"] else
              "inconsistent_winding" if b["inconsistent_shared_edges"] else
              "negative_volume" if volume <= 0 else "positive_consistent")
    return dict(schema="daedalus.app_winding_return.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), source=a, supplied=b, status=status,
                scope="Winding screen only. Positive signed volume does not prove a valid solid "
                      "or agreement with the source geometry.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    print(json.dumps(compare(p.parse_args().candidate.read_bytes()), indent=2, allow_nan=False))
