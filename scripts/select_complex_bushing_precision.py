"""Select per-bushing position precision using local clearance and topology screens."""
import argparse
import hashlib
import json
from pathlib import Path
import zlib

from scripts import compare_complex_bore_return as bore
from scripts import compare_complex_camera_pair as source
from scripts import screen_complex_bushing_quantization as quantize
from scripts import witness_complex_pin_clearance as witness
from scripts.audit_workcell_topology import topology
from scripts.prepare_animated_slide import parse, encode

SOURCE = "complex-workcell-001.glb"
BITS = (10, 12, 14, 16)
MAX_DELTA_UM = 5.


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def topology_rows(blob, names):
    scene = bore.load(blob)
    return {name: topology(bore.mesh_at(scene, name)) for name in names}


def choose(reference, options):
    """Choose the lowest registered bit depth meeting every local constraint."""
    result = []
    for name in sorted(reference):
        candidates = []
        for bits in BITS:
            row = options[bits][name]
            valid = (row["unresolved"] == 0 and row["changed_sign"] == 0
                     and row["max_metric_delta_um"] is not None
                     and row["max_metric_delta_um"] <= MAX_DELTA_UM
                     and row["topology"] == reference[name])
            candidates.append(dict(bits=bits, eligible=valid, changed_sign=row["changed_sign"],
                                   unresolved=row["unresolved"], max_metric_delta_um=row["max_metric_delta_um"],
                                   topology_unchanged=row["topology"] == reference[name]))
        selected = next((r["bits"] for r in candidates if r["eligible"]), None)
        result.append(dict(node=name, selected_bits=selected, candidates=candidates))
    return result


def assemble(raw, variants, decisions):
    doc, binary = parse(raw)
    data = bytearray(binary)
    nodes = {n.get("name"): n for n in doc["nodes"] if n.get("name", "").startswith("bushing-")}
    parsed = {bits: parse(blob) for bits, blob in variants.items()}
    for row in decisions:
        bits = row["selected_bits"]
        if bits is None:
            continue  # Preserve the source positions when no precision is eligible.
        other, other_data = parsed[bits]
        node = nodes[row["node"]]
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        index = primitive["attributes"]["POSITION"]
        acc, other_acc = doc["accessors"][index], other["accessors"][index]
        view, other_view = doc["bufferViews"][acc["bufferView"]], other["bufferViews"][other_acc["bufferView"]]
        if (acc["count"] != other_acc["count"] or view != other_view or acc.get("byteOffset", 0)
                or other_acc.get("byteOffset", 0)):
            raise ValueError("Position buffer layout changed")
        start = view.get("byteOffset", 0)
        end = start + view["byteLength"]
        if end > len(data) or end > len(other_data):
            raise ValueError("Position buffer exceeds binary chunk")
        data[start:end] = other_data[start:end]
        acc["min"], acc["max"] = other_acc["min"], other_acc["max"]
    return encode(doc, bytes(data))


def run(name=SOURCE, camera=False):
    raw = source.source_bytes(name)
    scene = bore.load(raw)
    names = sorted(n for n in scene.graph.nodes_geometry if n.startswith("bushing-"))
    if len(names) != 36:
        raise ValueError("Unexpected bushing roster")
    reference = topology_rows(raw, names)
    variants, options = {}, {}
    for bits in BITS:
        blob, _ = quantize.quantize(raw, bits)
        variants[bits] = blob
        report = witness.measure(name, blob, with_camera=False)
        topo = topology_rows(blob, names)
        options[bits] = {r["node"]: dict(r, topology=topo[r["node"]]) for r in report["nodes"]}
    decisions = choose(reference, options)
    candidate = assemble(raw, variants, decisions)
    checked = witness.measure(name, candidate, with_camera=False)
    actual_topology = topology_rows(candidate, names)
    for row, actual in zip(decisions, checked["nodes"], strict=True):
        if (row["node"] != actual["node"] or actual["changed_sign"] or actual["unresolved"]
                or actual["max_metric_delta_um"] is None or actual["max_metric_delta_um"] > MAX_DELTA_UM
                or actual_topology[row["node"]] != reference[row["node"]]):
            raise ValueError("Assembled candidate failed independent local checks")
    camera_result = dict(status="not_requested")
    if camera:
        ranked = sorted(checked["nodes"], key=lambda r: (-r["max_metric_delta_um"], r["node"]))
        selected = [r["node"] for r in ranked[:3]]
        camera_result = dict(status="sampled", nodes=selected,
                             rows=witness.camera.compare(raw, candidate, selected))
    size = lambda b: dict(glb_bytes=len(b), zlib9_bytes=len(zlib.compress(b, 9)), sha256=sha(b))
    report = dict(schema="daedalus.complex_bushing_precision_choice.v1", synthetic=True,
                  source=name, source_metrics=size(raw), candidate_metrics=size(candidate),
                  rule=dict(bits=list(BITS), max_metric_delta_um=MAX_DELTA_UM,
                            constraints="zero sampled sign changes, no unresolved samples, unchanged welded topology",
                            fallback="retain source positions"),
                  decisions=decisions, verified_changed_sign=checked["changed_sign_samples"],
                  verified_unresolved=checked["unresolved_samples"],
                  max_metric_delta_um=max(r["max_metric_delta_um"] for r in checked["nodes"]),
                  camera=camera_result, scope="Local per-position float32 rounding and zlib stream sizes. "
                  "The GLB is not a quantization codec. No service result, continuous fit or rendered detection is established.")
    return report, candidate


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", choices=tuple(source.PINS), default=SOURCE)
    p.add_argument("--camera", action="store_true")
    p.add_argument("--output", type=Path, help="Write the synthetic candidate to a new local file")
    args = p.parse_args()
    report, candidate = run(args.source, args.camera)
    if args.output:
        with args.output.open("xb") as f:
            f.write(candidate)
    print(json.dumps(report, indent=2, allow_nan=False))
