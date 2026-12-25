"""Compare GLB resource proxies for one pinned APP stress source and a supplied file."""
import argparse
import json
import struct
from pathlib import Path

from scripts.audit_app_input_limits import inspect_glb
from scripts.audit_app_stress_texture import digest, reference
from scripts.benchmark_app_stress_sources import CASES
from scripts.estimate_app_input_payload import payload


def profile(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds the local 256 MiB inspection limit")
    counts = inspect_glb(blob)
    size, _ = struct.unpack_from("<II", blob, 12)
    doc = json.loads(blob[20:20+size])
    packed = payload(doc, counts["image_dimensions"])
    return dict(bytes=len(blob), triangles=counts["triangles"], scene_nodes=counts["scene_nodes"],
                texture_count=counts["texture_count"], texture_pixels=counts["texture_pixels"],
                image_dimensions=[list(d) for d in counts["image_dimensions"]], **packed)


def compare(name, candidate):
    if name not in CASES:
        raise ValueError("Unknown stress source")
    source = reference(name)
    result = dict(schema="daedalus.app_return_resources.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate),
                  scope="GLB file size, instantiated triangle count and hypothetical packed "
                        "accessor plus RGBA8 mip payload. Not runtime, VRAM, cost or fidelity.")
    try:
        a, b = profile(source), profile(candidate)
        fields = ("bytes", "triangles", "scene_nodes", "texture_pixels", "hypothetical_payload_bytes")
        result.update(status="measured", source=a, supplied=b,
                      supplied_minus_source={k: b[k]-a[k] for k in fields},
                      supplied_over_source={k: b[k]/a[k] if a[k] else None for k in fields})
    except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def controls():
    return dict(schema="daedalus.app_return_resource_controls.v1",
                identity=compare(CASES[0], reference(CASES[0])),
                mesh_reduction=compare(CASES[1], reference(CASES[0])),
                texture_reduction=compare(CASES[2], reference(CASES[0])),
                combined_reduction=compare(CASES[3], reference(CASES[0])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=CASES)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.source) != bool(args.candidate):
        parser.error("Supply both --source and a candidate, or neither for local controls")
    report = compare(args.source, args.candidate.read_bytes()) if args.candidate else controls()
    print(json.dumps(report, indent=2, allow_nan=False))
