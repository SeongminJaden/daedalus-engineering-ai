"""Screen the four transfer-station meshes for changes in welded topology."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_topology import topology, WELD_M
from scripts import review_workcell_gate_return as gate
from scripts.prepare_workcell_gate_transfer import build
from scripts.prepare_animated_slide import parse, encode

NODES = ("transfer-deck", "transfer-pivot", "transfer-gate", "transfer-pallet")


def inspect(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, _ = parse(blob)
    if (doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1
            or any("uri" in item for item in doc.get("buffers", []) + doc.get("images", []))):
        raise ValueError("External or required extension resources are unsupported")
    for name in NODES:
        if sum(n.get("name") == name for n in doc["nodes"]) > 1:
            raise ValueError("Ambiguous station node")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = {}
    for name in NODES:
        if name not in scene.graph.nodes_geometry:
            continue
        _, geometry = scene.graph[name]
        mesh = scene.geometry[geometry]
        t = topology(mesh)
        # Euler characteristic of the welded triangle complex, for manifold checks.
        v, f = np.asarray(mesh.vertices), np.asarray(mesh.faces)
        _, inverse = np.unique(np.rint(v / WELD_M).astype(np.int64), axis=0, return_inverse=True)
        f = inverse[f]
        f = f[(f[:,0] != f[:,1]) & (f[:,1] != f[:,2]) & (f[:,2] != f[:,0])]
        edges = np.unique(np.sort(np.concatenate((f[:,[0,1]], f[:,[1,2]], f[:,[2,0]])), axis=1), axis=0)
        rows[name] = dict(components=t["components"], boundary_present=t["boundary_edges"] > 0,
                          nonmanifold_present=t["nonmanifold_edges"] > 0,
                          degenerate_present=t["degenerate_triangles"] > 0,
                          euler=int(len(np.unique(f)) - len(edges) + len(f)),
                          triangles=t["triangles"])
    return rows


def measure(candidate):
    source = gate.source_blob()
    a, b = inspect(source), inspect(candidate)
    if set(a) != set(NODES):
        raise ValueError("Incomplete source station")
    common = set(a) & set(b)
    # Triangle counts may change under remeshing without changing connectivity.
    signature = lambda row: {k:v for k,v in row.items() if k != "triangles"}
    return dict(schema="daedalus.gate_connectivity.v1", source_sha256=gate.sha(source),
                output_sha256=gate.sha(candidate), weld_grid_m=WELD_M, source=a, output=b,
                missing_nodes=sorted(set(a)-set(b)),
                changed_nodes=sorted(n for n in common if signature(a[n]) != signature(b[n])),
                scope="Local welded mesh connectivity of four station nodes. Does not establish "
                      "surface fidelity, assembly contact, material, motion or service provenance.")


def damaged_control():
    blob = build("synchronized")
    doc, binary = parse(blob)
    mesh, = [m for m in doc["meshes"] if m.get("name") == "transfer-gate"]
    indices = doc["accessors"][mesh["primitives"][0]["indices"]]
    if indices["count"] != 36:
        raise ValueError("Unexpected gate control mesh")
    indices["count"] -= 6
    return encode(doc, binary)


def controls():
    return dict(schema="daedalus.gate_connectivity_controls.v1", synthetic=True,
                identity=measure(build("synchronized")), open_gate=measure(damaged_control()))


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
