"""Compare per-node connectivity of the screened synthetic workcell."""
import argparse
from functools import lru_cache
import json
from pathlib import Path

from scripts.audit_workcell_topology import inspect, WELD_M
from scripts.prepare_web_occlusion_workcell import digest, prepare


@lru_cache(maxsize=1)
def baseline():
    source, _ = prepare()
    return digest(source), inspect(source)


def compare(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local connectivity size budget")
    sha, source = baseline()
    supplied = inspect(blob)
    shared = sorted(source.keys() & supplied.keys())
    # Face counts normally change during simplification. Keep them for context
    # while identifying the distinct connectivity and boundary changes.
    changes = {}
    for name in shared:
        fields = [key for key in ("components", "boundary_edges", "nonmanifold_edges",
                                  "degenerate_triangles") if source[name][key] != supplied[name][key]]
        if fields:
            changes[name] = dict(changed_fields=fields, source=source[name], supplied=supplied[name])
    return dict(schema="daedalus.web_screen_connectivity.v1", source_sha256=sha,
                supplied_sha256=digest(blob), weld_grid_m=WELD_M, source_nodes=len(source),
                supplied_nodes=len(supplied), missing_nodes=sorted(source.keys()-supplied.keys()),
                added_nodes=sorted(supplied.keys()-source.keys()), changed_nodes=changes,
                status="measured", scope="Per-node local quantized vertex connectivity. Names may change. "
                "Boundary and component changes need geometry review; physical attachment is unverified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes() if args.candidate else prepare()[0]), indent=2))
