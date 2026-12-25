"""Benchmark pinned synthetic APP source controls without running the service."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.audit_app_input_limits import check
from scripts.audit_app_stress_texture import reference, surface, texture_patches
from scripts.evaluate_app_surface import evaluate
from scripts.plan_app_input_controls import read_pinned

CASES = ("surface-128-512.glb", "surface-768-512.glb",
         "surface-128-4096.glb", "surface-768-4096.glb")


def benchmark():
    limits = {r["file"]: r for r in read_pinned("app-input-limits-v1.json")["cases"]}
    payloads = {r["file"]: r for r in read_pinned("app-input-payload-v1.json")["cases"]}
    rows = []
    for name in CASES:
        blob = reference(name)
        identity = check(limits[name], blob, "stress")
        payload = payloads[name]
        if identity["sha256"] != payload["sha256"]:
            raise ValueError("Source and payload manifests disagree")
        geometry = evaluate(blob)
        _, _, image = surface(blob)
        patches = texture_patches(image, image)
        rows.append(dict(file=name, sha256=hashlib.sha256(blob).hexdigest(),
                         bytes=len(blob), triangles=identity["triangles"],
                         texture_dimensions=list(image.size),
                         hypothetical_payload_bytes=payload["hypothetical_payload_bytes"],
                         geometry={k: geometry[k] for k in
                                   ("probes", "measured", "missing", "ambiguous", "rms_mm", "max_abs_mm")},
                         mean_patch_edge_strength=sum(p["source_edge_strength"] for p in patches)/len(patches)))
        del image
    return dict(schema="daedalus.app_stress_source_benchmark.v1", cases=rows,
                scope="Local source-only 2×2 geometry/texture controls. Height errors use the analytic "
                      "field at discrete probes. Texture edge strength is encoded RGB mean difference "
                      "per pixel and varies with source resolution. Payload is hypothetical, not GPU memory. "
                      "No APP execution or service result is implied.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    output = json.dumps(benchmark(), sort_keys=True, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end="")
