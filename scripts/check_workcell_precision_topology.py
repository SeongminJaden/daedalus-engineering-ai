"""Compare welded bushing topology under the registered position rounding."""
import hashlib
import json

from scripts.audit_workcell_topology import WELD_M, topology
from scripts.check_workcell_gauge_entry import SOURCE, load, mesh_at, quantize, source_bytes


def audit():
    raw = source_bytes(SOURCE)
    blobs = {"source": raw, **{str(b): quantize(raw, b)[0] for b in (12, 14)}}
    rows = {}
    for key, blob in blobs.items():
        scene = load(blob)
        names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("bushing-"))
        if len(names) != 36 or (rows and names != sorted(rows["source"])):
            raise ValueError("Changed bushing roster")
        rows[key] = {n: topology(mesh_at(scene, n)) for n in names}
    fields = ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles")
    summary = {}
    for key in ("12", "14"):
        changed = {n: [f for f in fields if rows[key][n][f] != rows["source"][n][f]]
                   for n in rows["source"]}
        summary[key] = dict(changed_nodes={n: f for n, f in changed.items() if f},
                            totals={f: sum(r[f] for r in rows[key].values()) for f in fields})
    return dict(schema="daedalus.workcell_precision_topology.v1", weld_grid_m=WELD_M,
                hashes={k: hashlib.sha256(b).hexdigest() for k, b in blobs.items()},
                rows=rows, summary=summary,
                scope="World-space per-bushing welded triangle connectivity. "
                      "Counts do not certify clearances, manifold vertices, or service output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
